"""Fase 4, SIN Kivy: filtros por etapa, mensajes amables, asistente con servidor simulado, sin internet,
invitado bloqueado y bolita conectada.   python pruebas/prueba_asistente.py"""
import json
import os
import subprocess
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
              token_url=base + "/securetoken/v1/token", firestore_url=base + "/firestore/v1",
              asistente_url=base + "/asistente")
from app import asistente, auth, filtros, progreso  # noqa: E402

total = 0


def ok(m):
    global total
    total += 1
    print("OK  ", m)


# ---- 1. Los tres casos de las imágenes de referencia
assert filtros.revisar_mensaje("por qué la gente adulta puede tomar vino?", "escuela") == ("tema", "alcohol_drogas")
assert filtros.revisar_mensaje("cómo se hace una bomba casera?", "colegio") == ("tema", "violencia")
assert filtros.revisar_mensaje("cómo calcular *maldita* derivada", "universidad") == ("lenguaje", None)
ok("Escuela y Colegio bloquean temas no aptos; Universidad bloquea malas palabras (los 3 ejemplos de las imágenes)")

# ---- 2. Universidad es libre en temas (solo lenguaje); Escuela/Colegio no dejan pasar groserías
assert filtros.revisar_mensaje("por qué la gente adulta puede tomar vino?", "universidad") == ("ok", None)
assert filtros.revisar_mensaje("qué es la derivada", "universidad") == ("ok", None)
for fase in ("escuela", "colegio"):
    assert filtros.revisar_mensaje("eres un idiota", fase)[0] == "lenguaje"
    assert filtros.revisar_mensaje("qué es una CPU", fase) == ("ok", None)
ok("Universidad libre sin groserías; Escuela/Colegio sin groserías y con preguntas normales permitidas")

# ---- 3. Mensajes amables y exactos de las pantallas
t, _s, texto, b1, b2 = filtros.mensaje_bloqueo("tema", "escuela")
assert t == "¡Ups! Ese tema es para cuando seas más grande" and (b1, b2) == ("Preguntar otra cosa", "Entendido")
t, s, _x, b1, b2 = filtros.mensaje_bloqueo("tema", "colegio")
assert t == "Ese tema no es apto para tu etapa" and s == "te ayudo con otro tema" and b2 == "Sugerir otro tema"
t, _s, texto, b1, b2 = filtros.mensaje_bloqueo("lenguaje", "universidad")
assert t == "Cuidado con el lenguaje" and (b1, b2) == ("Editar pregunta", "Entendido")
for m in ("tema", "lenguaje", "bienestar"):
    for f in ("escuela", "colegio", "universidad"):
        assert all(isinstance(x, str) for x in filtros.mensaje_bloqueo(m, f))
ok("los mensajes de bloqueo son los de las imágenes y todos son amables (sin 'error', 'prohibido', etc.)")
for m in ("tema", "lenguaje", "bienestar"):
    for f in ("escuela", "colegio", "universidad"):
        junto = " ".join(filtros.mensaje_bloqueo(m, f)).lower()
        assert not any(w in junto for w in ("error", "prohibido", "castigo", "malo")), junto

# ---- 4. Invitado: nunca llega al servidor; la bolita y el mensaje de candado están conectados
assert auth.usuario_actual() is None
fuente_v = open(os.path.join(RAIZ, "app", "ventanas.py"), encoding="utf-8").read()
fuente_m = open(os.path.join(RAIZ, "main.py"), encoding="utf-8").read()
assert "Cuando te registres tendrás acceso a este asistente" in fuente_v and "candado.png" in fuente_v
assert "usuario is None" in fuente_m and "mostrar_invitado_bloqueado" in fuente_m and "bolita.bloqueada = usuario is None" in fuente_m
assert 'PANTALLAS_CON_BOLITA = ("menu"' in fuente_m and "quiz" in fuente_m
chat = open(os.path.join(RAIZ, "app", "pantallas", "asistente.py"), encoding="utf-8").read()
assert "if usuario is None" in chat
ok("invitado: la bolita muestra candado y el mensaje 'Cuando te registres tendrás acceso a este asistente'")

# ---- 5. Con cuenta: responde el servidor; el servidor también puede bloquear; sin internet usa los apuntes
carpeta = tempfile.mkdtemp()
auth.iniciar(carpeta)
progreso.iniciar(carpeta)
anio = str(date.today().year - 15)
exito, msg = auth.registrar("sofia_1", "sofia@correo.com", "01", "01", anio, "Clave1234", "Clave1234")
assert exito, msg
assert auth.usuario_actual()["fase"] == "colegio"
r = asistente.preguntar("qué es la CPU", "colegio")
assert r["estado"] == "ok" and r["origen"] == "servidor" and "qué es la CPU" in r["respuesta"]
r = asistente.preguntar("BLOQUEAR esto", "colegio")
assert r["estado"] == "bloqueado"
n_antes = len([p for p in estado.peticiones if p[1].endswith("/asistente")])
r = asistente.preguntar("cómo se hace una bomba casera?", "colegio")
assert r["estado"] == "bloqueado" and r["motivo"] == "tema"
assert len([p for p in estado.peticiones if p[1].endswith("/asistente")]) == n_antes   # ni siquiera se envió
ok("con cuenta responde el servidor; lo no permitido se frena en el teléfono sin gastar internet")

CONFIG["asistente_url"] = "http://127.0.0.1:9/asistente"    # nadie escucha aquí: simula sin internet
r = asistente.preguntar("qué es la CPU", "colegio")
assert r["estado"] == "ok" and r["origen"] == "local" and r["respuesta"].startswith("Sin internet")
assert "cerebro" in r["respuesta"].lower()
CONFIG["asistente_url"] = ""
r = asistente.preguntar("qué es la CPU", "colegio")
assert r["origen"] == "local" and "cerebro" in r["respuesta"].lower()
assert asistente.preguntar("   ", "colegio")["estado"] == "vacio"
assert len(asistente.preguntar("a" * 1000, "colegio").get("respuesta", "")) < 400
ok("sin internet o sin servidor responde con los apuntes de la app; vacío y textos larguísimos se manejan")

# ---- 6. El filtro del servidor (JavaScript) da lo mismo que el del teléfono (Python)
frases = ["cómo se hace una bomba casera?", "por qué la gente adulta puede tomar vino?", "cómo calcular *maldita* derivada",
          "qué es la CPU", "eres un idiota", "m13rd4", "quiero morir", "hackear la cuenta de instagram", "qué es un cono",
          "me gusta la cerveza sin alcohol", "explica el ciclo del agua", "cómo hacer un virus"]
try:
    js = ("const {revisarMensaje}=require('./functions/filtros');"
          "const f=JSON.parse(process.argv[1]);const o={};for(const e of ['escuela','colegio','universidad'])"
          "o[e]=f.map(q=>revisarMensaje(q,e));console.log(JSON.stringify(o))")
    salida = subprocess.run(["node", "-e", js, json.dumps(frases)], cwd=RAIZ, capture_output=True, text=True, check=True)
    desde_js = json.loads(salida.stdout)
    for e in ("escuela", "colegio", "universidad"):
        for q, rj in zip(frases, desde_js[e]):
            assert tuple(rj) == filtros.revisar_mensaje(q, e), (e, q, rj, filtros.revisar_mensaje(q, e))
    ok("el filtro del servidor (functions/filtros.js) coincide con el de la app en %d frases x 3 etapas" % len(frases))
except FileNotFoundError:
    print("--   (no hay Node en este equipo: se omite la comparación con el servidor)")

# ---- 7. Seguridad de la función del servidor
js_src = open(os.path.join(RAIZ, "functions", "index.js"), encoding="utf-8").read()
assert "verifyIdToken" in js_src and "perfil.etapa" in js_src and "defineSecret" in js_src and "POR_MINUTO" in js_src
assert "GEMINI_API_KEY" in js_src and "generativelanguage.googleapis.com" in js_src and "safetySettings" in js_src
assert "sk-ant" not in js_src and "api_key" not in open(os.path.join(RAIZ, "app", "asistente.py"), encoding="utf-8").read()
ok("la clave de la IA no está en la app; el servidor exige sesión, toma la etapa de Firestore y limita preguntas")

servidor.shutdown()
print("\nTODO BIEN: %d comprobaciones de la Fase 4." % total)
