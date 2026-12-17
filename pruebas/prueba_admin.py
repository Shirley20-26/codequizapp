"""Perfil de administrador, SIN Kivy y con Firebase simulado: reconocer al admin, bloquear, editar/crear/eliminar preguntas,
avance de jugadores, contador de invitados y permisos.   python pruebas/prueba_admin.py"""
import os
import sys
import tempfile
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
sys.path.insert(0, AQUI)

import servidor_falso  # noqa: E402
from app.config import CONFIG  # noqa: E402

estado, servidor, base = servidor_falso.iniciar()
CONFIG.update(api_key="clave", project_id="proy", auth_url=base + "/identitytoolkit/v1",
              token_url=base + "/securetoken/v1/token", firestore_url=base + "/firestore/v1", asistente_url="")
from app import administracion as adm, auth, firebase, preguntas, progreso  # noqa: E402
from app.catalogo import TEMA_MIXTO, carreras_de, temas_de  # noqa: E402

total = 0


def ok(m):
    global total
    total += 1
    print("OK  ", m)


carpeta = tempfile.mkdtemp()
auth.iniciar(carpeta)
progreso.iniciar(carpeta)
CLAVE = "Clave1234"
ANIO = lambda edad: str(date.today().year - edad)  # noqa: E731


def registrar(nombre, correo, edad):
    exito, msg = auth.registrar(nombre, correo, "01", "01", ANIO(edad), CLAVE, CLAVE)
    assert exito, msg
    uid = auth.usuario_actual()["id"]
    auth.cerrar_sesion()
    return uid


ana = registrar("ana_cole", "ana@correo.com", 15)
beto = registrar("beto_uni", "beto@correo.com", 24)
admin_uid = registrar("admin_jefe", "admin@correo.com", 30)
estado.admins.add(admin_uid)
estado.docs[f"admins/{admin_uid}"] = {"rol": {"stringValue": "admin"}}   # lo que se crea a mano en la consola

# ---- 1. Solo el administrador entra al panel
ok_, _ = auth.iniciar_sesion("ana@correo.com", CLAVE)
assert ok_ and auth.usuario_actual()["es_admin"] is False
for funcion in (adm.listar_usuarios, adm.estadisticas, lambda: adm.progreso_de(ana)):
    try:
        funcion()
        raise AssertionError("un estudiante pudo usar el panel")
    except adm.SinPermiso:
        pass
try:    # y aunque se saltara la app, las reglas lo frenan
    firebase.confirmar([{"ruta": "preguntas/q9999", "datos": {"id": 9999}}], auth.id_token())
    raise AssertionError("un estudiante pudo escribir preguntas")
except firebase.ErrorFirebase as e:
    assert e.codigo == "PERMISSION_DENIED"
try:
    firebase.listar("usuarios", auth.id_token())
    raise AssertionError("un estudiante pudo listar a todos")
except firebase.ErrorFirebase as e:
    assert e.codigo == "PERMISSION_DENIED"
auth.cerrar_sesion()
ok_, _ = auth.iniciar_sesion("admin@correo.com", CLAVE)
assert ok_ and auth.usuario_actual()["es_admin"] is True
ok("el estudiante no ve el panel ni puede usar sus funciones (las reglas lo frenan); el admin sí es reconocido")

# ---- 2. Jugadores: lista, búsqueda, avance
usuarios = adm.listar_usuarios()
assert [u["nombre"] for u in usuarios] == ["admin_jefe", "ana_cole", "beto_uni"]
assert [u["nombre"] for u in adm.buscar(usuarios, "ANA")] == ["ana_cole"] and len(adm.buscar(usuarios, "")) == 3
assert [u["nombre"] for u in adm.buscar(usuarios, "beto@")] == ["beto_uni"]
c0 = next(iter(carreras_de("colegio")))
t0, info0 = next(iter(temas_de("colegio", c0).items()))
for nivel, sup in ((1, 1), (2, 0)):
    estado.docs[f"usuarios/{ana}/progreso/colegio__{c0}__{t0}__{nivel}"] = firebase.a_campos(
        {"fase": "colegio", "carrera": c0, "tema": t0, "nivel": nivel, "mejor_puntaje": 30 * nivel,
         "mejor_aciertos": 3, "intentos": 2, "superado": sup, "vistas": []})
r = adm.progreso_de(ana)
assert r["niveles_jugados"] == 2 and r["niveles_superados"] == 1 and r["intentos"] == 4 and r["puntos"] == 90
assert r["temas"][0]["nombre"] == info0["nombre"] and r["temas"][0]["total"] == len(info0["niveles"])
assert adm.progreso_de(beto)["niveles_jugados"] == 0
ok("el admin ve la lista de jugadores, busca por nombre o correo y revisa el avance de cada uno")

# ---- 3. Bloquear / desbloquear
try:
    adm.bloquear_usuario(admin_uid, True, "x")
    raise AssertionError("se bloqueó a sí mismo")
except ValueError:
    pass
adm.bloquear_usuario(ana, True, "Lenguaje ofensivo en el chat")
assert next(u for u in adm.listar_usuarios() if u["uid"] == ana)["bloqueado"] is True
tokens_ana = firebase.iniciar_sesion("ana@correo.com", CLAVE)         # Firebase la deja pasar, pero...
try:
    firebase.confirmar([{"ruta": f"usuarios/{ana}", "datos": {"puntos": 99}, "solo": ["puntos"]}], tokens_ana["idToken"])
    raise AssertionError("una cuenta bloqueada pudo guardar")
except firebase.ErrorFirebase as e:
    assert e.codigo == "PERMISSION_DENIED"
admin_tokens = dict(auth._estado)
auth.cerrar_sesion()
exito, msg = auth.iniciar_sesion("ana@correo.com", CLAVE)
assert not exito and "bloqueada" in msg and "Lenguaje ofensivo" in msg and auth.usuario_actual() is None
auth.iniciar_sesion("admin@correo.com", CLAVE)
adm.bloquear_usuario(ana, False)
auth.cerrar_sesion()
exito, msg = auth.iniciar_sesion("ana@correo.com", CLAVE)
assert exito, msg
auth.cerrar_sesion()
auth.iniciar_sesion("admin@correo.com", CLAVE)
ok("bloquear: no entra, no guarda y se le explica el motivo; desbloquear: vuelve todo; nadie puede bloquearse a sí mismo")

# ---- 4. Invitados + estadísticas
auth_actual = auth._actual
auth._actual = None
for _ in range(3):
    adm._contada = False
    assert adm.registrar_visita_invitado() is True
assert adm.registrar_visita_invitado() is False        # una sola vez por apertura de la app
auth._actual = auth_actual
e = adm.estadisticas()
assert e["invitados_hoy"] == 3 and e["invitados_7_dias"] == 3 and e["invitados_total"] == 3
assert e["jugadores"] == 3 and e["por_etapa"] == {"colegio": 1, "universidad": 2} and e["bloqueados"] == 0
assert adm.enviar_restablecer("ana@correo.com") and "ana@correo.com" in estado.correos_reset
ok("cuenta las entradas como invitado (hoy / 7 días / total) y da estadísticas de jugadores por etapa")

# ---- 5. Preguntas: editar, crear, eliminar y restaurar
lista = adm.preguntas_de("colegio", c0, t0, 1)
assert len(lista) >= 5 and not any(p["eliminada"] for p in lista)
primera = dict(lista[0])
ids_antes = {p["id"] for p in preguntas.banco("colegio", c0, t0, 1)}
primera["pregunta"] = "¿Pregunta editada por el administrador?"
adm.guardar_pregunta(primera)
assert any(p["pregunta"] == "¿Pregunta editada por el administrador?" for p in preguntas.banco("colegio", c0, t0, 1))
assert len(preguntas.banco("colegio", c0, t0, 1)) == len(ids_antes)

nueva = dict(fase="colegio", carrera=c0, tema=t0, nivel=1, pregunta="¿Qué hace la memoria RAM?",
             opciones=["Guarda datos mientras la computadora trabaja", "Imprime", "Carga la batería", "Dibuja"],
             correcta=0, explicacion="La RAM guarda temporalmente lo que se está usando.", fuente="Guía de hardware",
             imagen="colegio/hw_chip.png")
nuevo_id = adm.guardar_pregunta(nueva)
assert nuevo_id > max(p["id"] for p in preguntas.cargar_todas())
assert len(preguntas.banco("colegio", c0, t0, 1)) == len(ids_antes) + 1
assert f"preguntas/q{nuevo_id:04d}" in estado.docs
doc = firebase.de_campos(estado.docs[f"preguntas/q{nuevo_id:04d}"])
assert doc["etapa"] == "colegio" and doc["activa"] is True and doc["editada"] is True and doc["materia"] == info0["nombre"]

eliminada = next(p for p in adm.preguntas_de("colegio", c0, t0, 1) if p["id"] == nuevo_id)
adm.eliminar_pregunta(eliminada)
assert len(preguntas.banco("colegio", c0, t0, 1)) == len(ids_antes)
assert next(p for p in adm.preguntas_de("colegio", c0, t0, 1) if p["id"] == nuevo_id)["eliminada"] is True
adm.eliminar_pregunta(eliminada, eliminar=False)
assert len(preguntas.banco("colegio", c0, t0, 1)) == len(ids_antes) + 1

# una pregunta que viene dentro de la app (Universidad) también se puede eliminar, y el invitado deja de verla
cu = next(iter(carreras_de("universidad")))
q_uni = next(p for p in preguntas.cargar_todas() if p["fase"] == "universidad" and p["carrera"] == cu)
adm.eliminar_pregunta(dict(q_uni))
assert q_uni["id"] not in {p["id"] for p in preguntas.banco("universidad", cu, TEMA_MIXTO, 1)}
assert q_uni["id"] not in {p["id"] for p in preguntas.banco("universidad", cu, q_uni["tema"], q_uni["nivel"])}
adm.eliminar_pregunta(dict(q_uni), eliminar=False)
assert q_uni["id"] in {p["id"] for p in preguntas.banco("universidad", cu, TEMA_MIXTO, 1)}
# otro teléfono: baja los cambios del administrador al abrir la app
preguntas._cambios.clear()
adm.eliminar_pregunta(dict(q_uni))
preguntas._cambios.clear()
preguntas.cargar_cambios().join()
assert q_uni["id"] not in {p["id"] for p in preguntas.banco("universidad", cu, TEMA_MIXTO, 1)}
adm.eliminar_pregunta(dict(q_uni), eliminar=False)
ok("editar, crear, eliminar y restaurar preguntas; los cambios llegan a todos (también al invitado) al abrir la app")

# ---- 6. Validación de lo que escribe el admin
base_ok = dict(nueva)
casos = {
    "idiota": dict(base_ok, pregunta="¿Quién es un idiota en la clase?"),
    "opciones repetidas": dict(base_ok, opciones=["a", "a", "b", "c"]),
    "3 opciones": dict(base_ok, opciones=["a", "b", "c"]),
    "sin fuente": dict(base_ok, fuente=" "),
    "imagen que no existe": dict(base_ok, imagen="colegio/no_existe.png"),
    "correcta fuera de rango": dict(base_ok, correcta=7),
    "materia inventada": dict(base_ok, tema="inventado"),
    "universidad sin por qué": dict(base_ok, fase="universidad", carrera=cu, tema=q_uni["tema"], nivel=q_uni["nivel"]),
}
for nombre, p in casos.items():
    assert adm.validar_pregunta(p), nombre
assert adm.validar_pregunta(base_ok) is None
ok("el admin no puede guardar preguntas con groserías, opciones repetidas, sin fuente o con imágenes que no existen")

# ---- 7. Registro de acciones y reglas de Firebase
acciones = [firebase.de_campos(v)["accion"] for k, v in estado.docs.items() if k.startswith("auditoria/")]
for a in ("bloquear", "desbloquear", "editar_pregunta", "crear_pregunta", "eliminar_pregunta", "restaurar_pregunta", "restablecer_clave"):
    assert a in acciones, a
reglas = open(os.path.join(RAIZ, "firestore.rules"), encoding="utf-8").read()
for texto in ("function bloqueada(uid)", "esAdmin() && request.auth.uid != uid", "hasOnly(['bloqueado', 'motivo_bloqueo'])",
              "match /estadisticas_invitados/{dia}", "allow read: if esAdmin();", "match /auditoria/{id}",
              "allow update, delete: if false;", "esDueno(uid) && !bloqueada(uid)", "request.resource.data.opciones.size() == 4"):
    assert texto in reglas, texto
assert '"BLOQUEADO"' in open(os.path.join(RAIZ, "functions", "index.js"), encoding="utf-8").read()
ok("cada acción del admin queda en el registro (auditoria) y las reglas de Firebase cubren admin, bloqueo e invitados")

servidor.shutdown()
print("\nTODO BIEN: %d comprobaciones del perfil de administrador." % total)
