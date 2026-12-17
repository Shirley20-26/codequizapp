"""Cuentas con Firebase Auth. La contraseña nunca se guarda en el teléfono ni la ve la app
después de enviarla: Firebase la guarda cifrada (hash) en sus servidores.
En el teléfono solo queda el 'token de renovación' (sesion.json, carpeta privada de la app),
que se borra al cerrar sesión."""
import json
import os
import time
from datetime import date

from app import firebase
from app import validaciones as v
from app import filtros
from app.catalogo import GUARDAR_SESION_EN_TELEFONO

_ruta_sesion = None
_estado = {"uid": None, "id_token": None, "refresh": None, "expira": 0}
_actual = None
_observadores = []   # (al_entrar, al_salir): los usa progreso.py


def iniciar(carpeta):
    global _ruta_sesion
    os.makedirs(carpeta, exist_ok=True)
    _ruta_sesion = os.path.join(carpeta, "sesion.json")


def registrar_observador(al_entrar, al_salir):
    _observadores.append((al_entrar, al_salir))


# ---------------- sesión
def _guardar_sesion():
    if not _ruta_sesion or not GUARDAR_SESION_EN_TELEFONO:
        return
    with open(_ruta_sesion, "w", encoding="utf-8") as archivo:
        json.dump({"refresh": _estado["refresh"]}, archivo)
    try:
        os.chmod(_ruta_sesion, 0o600)
    except OSError:
        pass


def _borrar_sesion():
    if _ruta_sesion and os.path.exists(_ruta_sesion):
        os.remove(_ruta_sesion)


def id_token():
    """Token vigente para hablar con Firestore (se renueva solo)."""
    if not _estado["id_token"]:
        raise firebase.ErrorFirebase("NO_SESION")
    if time.time() > _estado["expira"] - 60:
        r = firebase.renovar(_estado["refresh"])
        _estado.update(id_token=r["idToken"], refresh=r["refreshToken"],
                       expira=time.time() + int(r["expiresIn"]))
        _guardar_sesion()
    return _estado["id_token"]


def _construir_actual(uid, perfil):
    edad = v.calcular_edad(date.fromisoformat(perfil["fecha_nacimiento"]))
    return {"id": uid, "usuario": perfil["nombre"], "correo": perfil["correo"],
            "edad": edad, "fase": v.fase_de_edad(edad), "rol": perfil.get("rol", "estudiante")}


def _abrir(uid, tokens, perfil):
    global _actual
    _estado.update(uid=uid, id_token=tokens["idToken"], refresh=tokens["refreshToken"],
                   expira=time.time() + int(tokens.get("expiresIn", 3600)))
    _actual = _construir_actual(uid, perfil)
    _actual["es_admin"] = _es_admin(uid, tokens["idToken"])
    _guardar_sesion()
    for al_entrar, _ in _observadores:
        try:
            al_entrar()
        except firebase.ErrorFirebase:
            pass   # el progreso se vuelve a cargar al guardar (ver progreso.py)


def _es_admin(uid, token):
    """Administrador = existe el documento admins/<uid> (solo se crea a mano en la consola de Firebase).
    Las reglas de Firebase vuelven a comprobarlo en cada acción del panel; esto solo decide si se muestra."""
    try:
        return firebase.leer_documento(f"admins/{uid}", token) is not None
    except firebase.ErrorFirebase:
        return False


def mensaje_bloqueo(perfil):
    motivo = (perfil.get("motivo_bloqueo") or "").strip()
    return "Tu cuenta está bloqueada. Habla con el administrador." + (f"\nMotivo: {motivo}" if motivo else "")


def _error(e):
    return False, firebase.mensaje_amigable(e.codigo)


# ---------------- lo que usan las pantallas (llamar en un hilo: usan internet)
def registrar(nombre, correo, dia, mes, anio, clave, clave2):
    """Devuelve (True, None) o (False, mensaje)."""
    nombre, correo = nombre.strip(), correo.strip().lower()
    error = v.validar_usuario(nombre) or filtros.validar_nombre(nombre) or v.validar_correo(correo)
    if error:
        return False, error
    fecha, error = v.validar_fecha_nacimiento(dia, mes, anio)
    if error:
        return False, error
    error = v.validar_clave(clave)
    if error:
        return False, error
    if clave != clave2:
        return False, "Las contraseñas no coinciden."

    try:
        tokens = firebase.registrar_cuenta(correo, clave)
    except firebase.ErrorFirebase as e:
        return _error(e)

    uid = tokens["localId"]
    perfil = {"correo": correo, "nombre": nombre, "fecha_nacimiento": fecha.isoformat(),
              "etapa": v.fase_de_edad(v.calcular_edad(fecha)), "puntos": 0, "medallas": 0,
              "rol": "estudiante", "creado": firebase.Tiempo(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))}
    try:
        firebase.crear_documento("usuarios", uid, perfil, tokens["idToken"])
    except firebase.ErrorFirebase as e:
        try:   # no dejamos una cuenta "a medias": se deshace
            firebase.eliminar_cuenta(tokens["idToken"])
        except firebase.ErrorFirebase:
            pass
        return False, "No se pudo terminar tu registro. " + firebase.mensaje_amigable(e.codigo)

    _abrir(uid, tokens, perfil)
    return True, None


def iniciar_sesion(correo, clave):
    """Devuelve (True, None) o (False, mensaje)."""
    correo = correo.strip().lower()
    if not correo or not clave:
        return False, "Escribe tu correo y tu contraseña."
    if v.validar_correo(correo):
        return False, "Escribe un correo válido."
    try:
        tokens = firebase.iniciar_sesion(correo, clave)
        perfil = firebase.leer_documento(f"usuarios/{tokens['localId']}", tokens["idToken"])
    except firebase.ErrorFirebase as e:
        return _error(e)
    if perfil is None:
        return False, "Tu cuenta no tiene perfil. Pide ayuda al administrador."
    if perfil.get("bloqueado"):
        return False, mensaje_bloqueo(perfil)
    _abrir(tokens["localId"], tokens, perfil)
    return True, None


def recuperar_clave(correo):
    """Envía el correo de Firebase para cambiar la contraseña. Siempre responde igual
    (así nadie puede averiguar qué correos están registrados)."""
    correo = correo.strip().lower()
    if v.validar_correo(correo):
        return False, "Escribe un correo válido."
    try:
        firebase.enviar_restablecer(correo)
    except firebase.ErrorFirebase as e:
        if e.codigo not in ("EMAIL_NOT_FOUND",):
            return _error(e)
    return True, "Si el correo está registrado, te enviamos un enlace para cambiar tu contraseña."


def restaurar_sesion():
    """Al abrir la app. Devuelve (True, None) o (False, motivo) con motivo 'sin_conexion' o None."""
    if not _ruta_sesion or not os.path.exists(_ruta_sesion):
        return False, None
    try:
        with open(_ruta_sesion, encoding="utf-8") as archivo:
            refresh = json.load(archivo)["refresh"]
        tokens = firebase.renovar(refresh)
        perfil = firebase.leer_documento(f"usuarios/{tokens['localId']}", tokens["idToken"])
    except firebase.ErrorFirebase as e:
        return False, ("sin_conexion" if e.codigo == "SIN_CONEXION" else None)
    except (OSError, ValueError, KeyError):
        return False, None
    if perfil is None:
        return False, None
    if perfil.get("bloqueado"):
        _borrar_sesion()
        return False, None
    _abrir(tokens["localId"], tokens, perfil)
    return True, None


def cerrar_sesion():
    global _actual
    _estado.update(uid=None, id_token=None, refresh=None, expira=0)
    _actual = None
    _borrar_sesion()
    for _, al_salir in _observadores:
        al_salir()


def usuario_actual():
    return _actual
