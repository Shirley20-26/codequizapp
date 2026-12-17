"""Servidor que imita lo que usamos de Firebase (Auth + Firestore REST + el asistente),
para probar sin internet. Sigue los formatos de la documentación oficial.
OJO: es una imitación; la prueba final siempre es con tu proyecto real de Firebase."""
import json
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Estado:
    def __init__(self, proyecto="proy"):
        self.proyecto = proyecto
        self.cuentas = {}        # correo -> {"uid", "clave", "fallos"}
        self.tokens = {}         # idToken -> uid
        self.refrescos = {}      # refreshToken -> uid
        self.docs = {}           # "usuarios/u1" -> {campo: valor Firestore}
        self.admins = set()
        self.correos_reset = []
        self.n = 0
        self.expira_en = "3600"
        self.fallar_perfil = False     # simula que falla crear el perfil (403)
        self.fallar_listado = False    # simula que falla leer el progreso (500)
        self.peticiones = []           # (metodo, ruta) para contar lecturas/escrituras

    def nuevo_token(self, uid):
        self.n += 1
        t, r = f"id{self.n}_{uid}", f"rf{self.n}_{uid}"
        self.tokens[t], self.refrescos[r] = uid, uid
        return t, r


def _doc(estado, ruta):
    return {"name": f"projects/{estado.proyecto}/databases/(default)/documents/{ruta}",
            "fields": estado.docs[ruta]}


def crear_servidor(estado):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        # ---------- utilidades
        def _json(self, codigo, cuerpo):
            datos = json.dumps(cuerpo).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def _error(self, codigo, mensaje, estado_txt=None):
            e = {"code": codigo, "message": mensaje}
            if estado_txt:
                e["status"] = estado_txt
            self._json(codigo, {"error": e})

        def _cuerpo(self):
            n = int(self.headers.get("Content-Length") or 0)
            crudo = self.rfile.read(n).decode() if n else ""
            if "x-www-form-urlencoded" in (self.headers.get("Content-Type") or ""):
                return {k: v[0] for k, v in urllib.parse.parse_qs(crudo).items()}
            return json.loads(crudo) if crudo else {}

        def _uid(self):
            auth = self.headers.get("Authorization", "")
            return estado.tokens.get(auth[7:]) if auth.startswith("Bearer ") else None

        def _permitido(self, ruta, escritura):
            """Imita las reglas de firestore.rules (a nivel de documento; los campos permitidos se revisan en la regla real)."""
            uid = self._uid()
            partes = ruta.split("/")
            es_admin = uid in estado.admins
            if partes[0] == "preguntas":
                return (not escritura) or es_admin
            if partes[0] == "admins":
                return (not escritura) and uid is not None and uid == partes[1]
            if partes[0] == "auditoria":
                return es_admin
            if partes[0] == "estadisticas_invitados":
                return True if escritura else es_admin         # cualquiera suma 1; solo el admin lee
            if partes[0] == "usuarios" and len(partes) >= 2:
                dueno = uid is not None and uid == partes[1]
                if not escritura:
                    return dueno or es_admin
                if es_admin and len(partes) == 2 and not dueno:
                    return True                                  # bloquear / desbloquear a otra persona
                bloqueado = estado.docs.get(f"usuarios/{partes[1]}", {}).get("bloqueado", {}).get("booleanValue") is True
                return dueno and not bloqueado
            return False

        # ---------- enrutador
        def do_GET(self):
            self._despachar("GET")

        def do_POST(self):
            self._despachar("POST")

        def do_PATCH(self):
            self._despachar("PATCH")

        def _despachar(self, metodo):
            url = urllib.parse.urlparse(self.path)
            ruta, consulta = url.path, urllib.parse.parse_qs(url.query)
            estado.peticiones.append((metodo, ruta))
            if "/accounts:" in ruta:
                return self._auth(ruta.split("accounts:")[1], self._cuerpo())
            if ruta.endswith("/token"):
                return self._refrescar(self._cuerpo())
            if ruta.endswith("/asistente"):
                return self._asistente(self._cuerpo())
            if "/documents" in ruta:
                return self._firestore(metodo, ruta, consulta)
            self._error(404, "no existe")

        # ---------- Auth
        def _auth(self, accion, c):
            correo = (c.get("email") or "").lower()
            if accion == "signUp":
                if "@" not in correo:
                    return self._error(400, "INVALID_EMAIL")
                if correo in estado.cuentas:
                    return self._error(400, "EMAIL_EXISTS")
                if len(c.get("password", "")) < 6:
                    return self._error(400, "WEAK_PASSWORD : Password should be at least 6 characters")
                uid = f"u{len(estado.cuentas) + 1}"
                estado.cuentas[correo] = {"uid": uid, "clave": c["password"], "fallos": 0}
                t, r = estado.nuevo_token(uid)
                return self._json(200, {"idToken": t, "email": correo, "refreshToken": r,
                                        "expiresIn": estado.expira_en, "localId": uid})
            if accion == "signInWithPassword":
                cuenta = estado.cuentas.get(correo)
                if cuenta and cuenta["fallos"] >= 5:
                    return self._error(400, "TOO_MANY_ATTEMPTS_TRY_LATER")
                if not cuenta or cuenta["clave"] != c.get("password"):
                    if cuenta:
                        cuenta["fallos"] += 1
                    return self._error(400, "INVALID_LOGIN_CREDENTIALS")
                cuenta["fallos"] = 0
                t, r = estado.nuevo_token(cuenta["uid"])
                return self._json(200, {"idToken": t, "email": correo, "refreshToken": r,
                                        "expiresIn": estado.expira_en, "localId": cuenta["uid"],
                                        "registered": True})
            if accion == "sendOobCode":
                if correo not in estado.cuentas:
                    return self._error(400, "EMAIL_NOT_FOUND")
                estado.correos_reset.append(correo)
                return self._json(200, {"email": correo})
            if accion == "delete":
                uid = estado.tokens.get(c.get("idToken"))
                for k in [k for k, v in estado.cuentas.items() if v["uid"] == uid]:
                    del estado.cuentas[k]
                return self._json(200, {})
            self._error(400, "OPERATION_NOT_ALLOWED")

        def _refrescar(self, c):
            uid = estado.refrescos.get(c.get("refresh_token"))
            if not uid:
                return self._error(400, "INVALID_REFRESH_TOKEN")
            t, r = estado.nuevo_token(uid)
            self._json(200, {"id_token": t, "refresh_token": r, "expires_in": estado.expira_en,
                             "user_id": uid, "token_type": "Bearer"})

        def _asistente(self, c):
            if not self._uid():
                return self._error(401, "UNAUTHENTICATED")
            if "BLOQUEAR" in c.get("mensaje", ""):       # el servidor también puede decir que no (repite el filtro)
                return self._json(200, {"bloqueado": True, "motivo": "tema"})
            self._json(200, {"respuesta": "Respuesta de prueba a: " + c.get("mensaje", "")})

        # ---------- Firestore
        def _firestore(self, metodo, ruta, consulta):
            resto = ruta.split("/documents", 1)[1]
            if resto == ":runQuery":
                return self._consultar(self._cuerpo())
            if resto == ":commit":
                return self._commit(self._cuerpo())
            ruta_doc = resto.strip("/")
            partes = ruta_doc.split("/")
            es_coleccion = len(partes) % 2 == 1

            if metodo == "GET" and es_coleccion:
                if estado.fallar_listado:
                    return self._error(500, "fallo simulado", "INTERNAL")
                if not self._permitido(ruta_doc + "/x", False) and partes[0] != "preguntas":
                    return self._error(403, "Missing or insufficient permissions.", "PERMISSION_DENIED")
                docs = [_doc(estado, k) for k in sorted(estado.docs)
                        if k.startswith(ruta_doc + "/") and k.count("/") == len(partes)]
                return self._json(200, {"documents": docs} if docs else {})
            if metodo == "GET":
                if not self._permitido(ruta_doc, False):
                    return self._error(403, "Missing or insufficient permissions.", "PERMISSION_DENIED")
                if ruta_doc not in estado.docs:
                    return self._error(404, "Document not found", "NOT_FOUND")
                return self._json(200, _doc(estado, ruta_doc))
            if metodo == "POST" and es_coleccion:            # crear con documentId
                nuevo = f"{ruta_doc}/{consulta['documentId'][0]}"
                if estado.fallar_perfil or not self._permitido(nuevo, True):
                    return self._error(403, "Missing or insufficient permissions.", "PERMISSION_DENIED")
                if nuevo in estado.docs:
                    return self._error(409, "Document already exists", "ALREADY_EXISTS")
                estado.docs[nuevo] = self._cuerpo()["fields"]
                return self._json(200, _doc(estado, nuevo))
            self._error(400, "operación no soportada", "INVALID_ARGUMENT")

        def _consultar(self, c):
            q = c["structuredQuery"]
            coleccion = q["from"][0]["collectionId"]
            donde = q.get("where", {})
            filtros = donde["compositeFilter"]["filters"] if "compositeFilter" in donde else [donde]
            if not self._permitido(coleccion + "/x", False):
                return self._error(403, "Missing or insufficient permissions.", "PERMISSION_DENIED")
            salida = []
            for ruta, campos in sorted(estado.docs.items()):
                if not (ruta.startswith(coleccion + "/") and ruta.count("/") == 1):
                    continue
                if all(campos.get(f["fieldFilter"]["field"]["fieldPath"]) == f["fieldFilter"]["value"]
                       for f in filtros):
                    salida.append({"document": _doc(estado, ruta), "readTime": "2026-01-01T00:00:00Z"})
            self._json(200, salida or [{"readTime": "2026-01-01T00:00:00Z"}])

        def _commit(self, c):
            for w in c["writes"]:       # primero se revisa todo: todas o ninguna
                ruta = w["update"]["name"].split("/documents/")[1]
                if not self._permitido(ruta, True):
                    return self._error(403, "Missing or insufficient permissions.", "PERMISSION_DENIED")
            for w in c["writes"]:
                ruta = w["update"]["name"].split("/documents/")[1]
                if "updateTransforms" in w:                      # incrementos (contador de invitados)
                    doc = estado.docs.setdefault(ruta, {})
                    for tr in w["updateTransforms"]:
                        actual = int(doc.get(tr["fieldPath"], {}).get("integerValue", "0"))
                        doc[tr["fieldPath"]] = {"integerValue": str(actual + int(tr["increment"]["integerValue"]))}
                    continue
                nuevos = w["update"].get("fields", {})
                mascara = w.get("updateMask", {}).get("fieldPaths")
                if mascara:
                    estado.docs.setdefault(ruta, {}).update({k: nuevos[k] for k in mascara if k in nuevos})
                else:
                    estado.docs[ruta] = nuevos
            self._json(200, {"writeResults": [{} for _ in c["writes"]]})

    class Servidor(ThreadingHTTPServer):
        request_queue_size = 256      # cola de espera grande: el simulador aguanta decenas de conexiones a la vez

    return Servidor(("127.0.0.1", 0), H)


def iniciar(estado=None):
    estado = estado or Estado()
    servidor = crear_servidor(estado)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return estado, servidor, f"http://127.0.0.1:{servidor.server_address[1]}"
