"""Cliente mínimo de Firebase por REST (Auth + Firestore), solo con la librería estándar.
Nunca se usa la clave de administrador: solo la clave de API web, que es pública por diseño.
La seguridad de los datos la dan las reglas de Firestore (firestore.rules)."""
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

from app.config import CONFIG


class ErrorFirebase(Exception):
    def __init__(self, codigo, detalle=""):
        super().__init__(f"{codigo} {detalle}".strip())
        self.codigo = codigo
        self.detalle = detalle


class Tiempo(str):
    """Texto que se guarda como 'timestamp' en Firestore (ISO 8601)."""


# ---------------------------------------------------------------- mensajes
MENSAJES = {
    "EMAIL_EXISTS": "Ya tienes cuenta, inicia sesión.",
    "INVALID_LOGIN_CREDENTIALS": "Correo o contraseña incorrectos.",
    "INVALID_PASSWORD": "Correo o contraseña incorrectos.",
    "EMAIL_NOT_FOUND": "Correo o contraseña incorrectos.",
    "USER_DISABLED": "Esta cuenta está desactivada.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Demasiados intentos. Espera unos minutos e inténtalo otra vez.",
    "WEAK_PASSWORD": "La contraseña es muy débil. Usa letras y números.",
    "INVALID_EMAIL": "Escribe un correo válido.",
    "MISSING_PASSWORD": "Escribe tu contraseña.",
    "OPERATION_NOT_ALLOWED": "El ingreso con correo no está activado en Firebase.",
    "SIN_CONEXION": "No hay conexión. Revisa tu internet e inténtalo otra vez.",
    "PERMISSION_DENIED": "No tienes permiso para hacer eso.",
    "NO_CONFIGURADO": "La app aún no está conectada a Firebase (falta config_local.json).",
    "NO_SESION": "Tu sesión terminó. Inicia sesión otra vez.",
    "TOKEN_EXPIRED": "Tu sesión terminó. Inicia sesión otra vez.",
    "INVALID_REFRESH_TOKEN": "Tu sesión terminó. Inicia sesión otra vez.",
}


def mensaje_amigable(codigo):
    if codigo in MENSAJES:
        return MENSAJES[codigo]
    if "API_KEY" in codigo or "API key" in codigo:
        return "La clave de Firebase no es válida. Revisa config_local.json."
    return f"Ocurrió un problema ({codigo}). Inténtalo otra vez."


# ---------------------------------------------------------------- red
_contexto = None


def _ssl():
    global _contexto
    if _contexto is None:
        try:
            import certifi  # en Android hace falta para validar los certificados
            _contexto = ssl.create_default_context(cafile=certifi.where())
        except Exception:   # noqa: BLE001
            _contexto = ssl.create_default_context()
    return _contexto


def _codigo_de_error(cuerpo):
    try:
        error = json.loads(cuerpo).get("error", {})
        mensaje = str(error.get("message", ""))
        primera = mensaje.split(" ")[0].rstrip(":")
        if re.fullmatch(r"[A-Z][A-Z0-9_]+", primera):
            return primera
        return error.get("status") or mensaje or "ERROR"
    except (ValueError, AttributeError):
        return "ERROR"


def post_json(url, cuerpo=None, token=None, metodo="POST", timeout=12, formulario=False):
    """Una petición HTTP. Devuelve el JSON de respuesta o lanza ErrorFirebase."""
    if formulario:
        datos = urllib.parse.urlencode(cuerpo).encode()
        tipo = "application/x-www-form-urlencoded"
    else:
        datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
        tipo = "application/json"
    peticion = urllib.request.Request(url, data=datos, method=metodo)
    peticion.add_header("Content-Type", tipo)
    if token:
        peticion.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(peticion, timeout=timeout, context=_ssl()) as respuesta:
            texto = respuesta.read().decode("utf-8")
            return json.loads(texto) if texto else {}
    except urllib.error.HTTPError as e:          # el servidor respondió con un error
        raise ErrorFirebase(_codigo_de_error(e.read().decode("utf-8", "replace"))) from None
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError):
        raise ErrorFirebase("SIN_CONEXION") from None


def _revisar_config():
    if not (CONFIG["api_key"] and CONFIG["project_id"]):
        raise ErrorFirebase("NO_CONFIGURADO")


# ---------------------------------------------------------------- Auth
def _auth(accion, cuerpo):
    _revisar_config()
    clave = urllib.parse.quote(CONFIG["api_key"])
    return post_json(f"{CONFIG['auth_url']}/accounts:{accion}?key={clave}", cuerpo)


def registrar_cuenta(correo, clave):
    return _auth("signUp", {"email": correo, "password": clave, "returnSecureToken": True})


def iniciar_sesion(correo, clave):
    return _auth("signInWithPassword", {"email": correo, "password": clave, "returnSecureToken": True})


def enviar_restablecer(correo):
    return _auth("sendOobCode", {"requestType": "PASSWORD_RESET", "email": correo})


def eliminar_cuenta(id_token):
    return _auth("delete", {"idToken": id_token})


def renovar(refresh_token):
    _revisar_config()
    clave = urllib.parse.quote(CONFIG["api_key"])
    r = post_json(f"{CONFIG['token_url']}?key={clave}",
                  {"grant_type": "refresh_token", "refresh_token": refresh_token}, formulario=True)
    return {"idToken": r["id_token"], "refreshToken": r["refresh_token"],
            "expiresIn": r.get("expires_in", "3600"), "localId": r.get("user_id", "")}


# ---------------------------------------------------------------- Firestore: valores
def codificar(valor):
    if valor is None:
        return {"nullValue": None}
    if isinstance(valor, bool):
        return {"booleanValue": valor}
    if isinstance(valor, int):
        return {"integerValue": str(valor)}
    if isinstance(valor, float):
        return {"doubleValue": valor}
    if isinstance(valor, Tiempo):
        return {"timestampValue": str(valor)}
    if isinstance(valor, str):
        return {"stringValue": valor}
    if isinstance(valor, (list, tuple)):
        return {"arrayValue": {"values": [codificar(x) for x in valor]} if valor else {}}
    if isinstance(valor, dict):
        return {"mapValue": {"fields": a_campos(valor)}}
    raise TypeError(f"Tipo no soportado: {type(valor)}")


def decodificar(campo):
    (tipo, valor), = campo.items()
    if tipo == "nullValue":
        return None
    if tipo == "integerValue":
        return int(valor)
    if tipo == "arrayValue":
        return [decodificar(x) for x in valor.get("values", [])]
    if tipo == "mapValue":
        return de_campos(valor.get("fields", {}))
    return valor     # string, boolean, double, timestamp


def a_campos(datos):
    return {k: codificar(v) for k, v in datos.items()}


def de_campos(campos):
    return {k: decodificar(v) for k, v in campos.items()}


# ---------------------------------------------------------------- Firestore: documentos
def _raiz():
    _revisar_config()
    return f"projects/{CONFIG['project_id']}/databases/(default)/documents"


def _url(ruta=""):
    return f"{CONFIG['firestore_url']}/{_raiz()}" + (f"/{ruta}" if ruta else "")


def leer_documento(ruta, token=None):
    """Devuelve el documento como dict, o None si no existe."""
    try:
        r = post_json(_url(ruta), None, token, metodo="GET")
    except ErrorFirebase as e:
        if e.codigo == "NOT_FOUND":
            return None
        raise
    return de_campos(r.get("fields", {}))


def crear_documento(coleccion, doc_id, datos, token=None):
    """Crea un documento nuevo. Falla con ALREADY_EXISTS si ya existe."""
    consulta = urllib.parse.urlencode({"documentId": doc_id})
    return post_json(f"{_url(coleccion)}?{consulta}", {"fields": a_campos(datos)}, token)


def listar(ruta_coleccion, token=None):
    """Todos los documentos de una colección: lista de dicts (con '_id')."""
    salida, pagina = [], None
    while True:
        consulta = {"pageSize": 300}
        if pagina:
            consulta["pageToken"] = pagina
        r = post_json(f"{_url(ruta_coleccion)}?{urllib.parse.urlencode(consulta)}", None, token, metodo="GET")
        for doc in r.get("documents", []):
            d = de_campos(doc.get("fields", {}))
            d["_id"] = doc["name"].rsplit("/", 1)[-1]
            salida.append(d)
        pagina = r.get("nextPageToken")
        if not pagina:
            return salida


def consultar(coleccion, igual_a, limite=200, token=None):
    """SELECT * FROM coleccion WHERE campo = valor [AND ...]  (solo igualdades)."""
    filtros = [{"fieldFilter": {"field": {"fieldPath": k}, "op": "EQUAL", "value": codificar(v)}}
               for k, v in igual_a.items()]
    donde = filtros[0] if len(filtros) == 1 else {"compositeFilter": {"op": "AND", "filters": filtros}}
    cuerpo = {"structuredQuery": {"from": [{"collectionId": coleccion}], "where": donde, "limit": limite}}
    r = post_json(f"{_url()}:runQuery", cuerpo, token)
    salida = []
    for fila in r:
        if "document" in fila:
            d = de_campos(fila["document"].get("fields", {}))
            d["_id"] = fila["document"]["name"].rsplit("/", 1)[-1]
            salida.append(d)
    return salida


def confirmar(escrituras, token=None):
    """Varias escrituras en una sola llamada (todas o ninguna).
    escrituras = [{"ruta": "...", "datos": {...}, "solo": ["campo1", ...] o None}]"""
    writes = []
    for e in escrituras:
        w = {"update": {"name": f"{_raiz()}/{e['ruta']}", "fields": a_campos(e["datos"])}}
        if e.get("solo"):
            w["updateMask"] = {"fieldPaths": e["solo"]}
        writes.append(w)
    return post_json(f"{_url()}:commit", {"writes": writes}, token)


def sumar_uno(ruta, campo, token=None):
    """Suma 1 a un campo numérico del documento (lo crea si no existe). Es atómico: dos personas a la vez no se pisan."""
    cuerpo = {"writes": [{"update": {"name": f"{_raiz()}/{ruta}"},
                          "updateTransforms": [{"fieldPath": campo, "increment": {"integerValue": "1"}}]}]}
    return post_json(f"{_url()}:commit", cuerpo, token)
