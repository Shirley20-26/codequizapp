"""Asistente virtual (Fase 4). Solo funciona con cuenta; el invitado lo ve bloqueado con candado.
Orden de trabajo de preguntar():
  1. Filtro en el teléfono (app/filtros.py): lenguaje y temas según la etapa. El servidor lo repite.
  2. Si hay 'asistente_url' (función de Firebase, ver LEEME_ASISTENTE.md): responde la IA desde el servidor.
  3. Si no, y hay 'gemini_api_key': llama a Gemini directo (la clave queda dentro del APK: solo para pruebas).
  4. Si nada de lo anterior funciona: responde con los apuntes de la propia app (banco de preguntas).
Si la IA estaba configurada pero falló, la respuesta local lleva un aviso con el código del error.
Resultado: dict con 'estado' = 'ok' | 'bloqueado' | 'vacio' y, según el caso, 'respuesta' o 'motivo'."""
import re

from app import auth, filtros, firebase
from app.config import CONFIG

LIMITE = 300   # letras por pregunta (el servidor aplica el mismo límite)
_PARAR = set("""que como para por una uno unos unas los las del con sin sobre entre este esta estos estas ese esa eso
que cual cuales cuando donde quien quienes porque pero mas muy tambien puede pueden hace hacen hacer son ser esta estan
hay los las del con por una uno sin mas muy son ser que tiene tienen significa significan explica explicame dime quiero saber""".split())


def _palabras(texto):
    return {p for p in re.findall(r"[a-z0-9]+", filtros.normalizar(texto)) if len(p) >= 3 and p not in _PARAR}


def respuesta_local(texto, fase, contexto=None):
    """Busca en los apuntes de la app (preguntas de la misma etapa) y responde con la explicación y la fuente."""
    from app import preguntas
    buscadas = _palabras(texto)
    materia = filtros.normalizar((contexto or {}).get("materia", ""))
    mejor, nota = None, (0, 0)
    for p in preguntas.cargar_todas():
        if p["fase"] != fase:
            continue
        coincide = len(buscadas & _palabras(p["pregunta"] + " " + p.get("explicacion", "") + " " + p.get("materia", "")))
        extra = 1 if materia and filtros.normalizar(p.get("materia", "")) == materia else 0   # desempata
        if (coincide, extra) > nota:
            mejor, nota = p, (coincide, extra)
    # hace falta que coincida al menos el 60 % de las palabras clave (si no, mejor decir que no se sabe)
    if not mejor or nota[0] < max(1, -(-len(buscadas) * 3 // 5)):
        return ("Todavía no encuentro eso en mis apuntes. Prueba con otras palabras o pregunta por un tema de "
                "tus materias.")
    texto = f"Esto es lo que sé: {mejor['explicacion']}"
    if mejor.get("fuente"):
        texto += f"\nFuente: {mejor['fuente']}"
    return texto

MODELO = "gemini-3.5-flash-lite"   # si Google lo retira, cambia solo este nombre


def _codigo(e):
    """Código corto del error, para mostrarlo en el aviso."""
    return str(getattr(e, "codigo", None) or getattr(e, "code", None) or type(e).__name__)


def _preguntar_servidor(texto, contexto=None):
    """Pregunta a la función de Firebase (la clave de Gemini vive en el servidor, no en el APK)."""
    cuerpo = {"mensaje": texto}
    if contexto:
        cuerpo["contexto"] = contexto
    return firebase.post_json(CONFIG["asistente_url"], cuerpo, token=auth.id_token(), timeout=30)


def _preguntar_gemini_directo(texto, fase, contexto=None):
    """Llama directo a Gemini sin Firebase (solo pruebas: la clave viaja dentro del APK)."""
    import json
    import urllib.request
    key = CONFIG.get("gemini_api_key", "")
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
    reglas = {
        "escuela": "Hablas con un niño de 7 a 11 años: frases muy cortas, tono tierno, solo temas escolares aptos para niños.",
        "colegio": "Hablas con un adolescente de 12 a 17 años: explica con claridad, solo temas de estudio aptos para su edad.",
    }.get(fase, "Hablas con un estudiante universitario: responde con rigor académico.")
    instruccion = ("Eres el asistente de estudio de CodeQuiz. Responde siempre en español, en máximo 120 palabras, "
                   "con un ejemplo corto. " + reglas + " Rechaza con amabilidad temas peligrosos, sexuales, de drogas, "
                   "armas o violencia.")
    datos = {
        "systemInstruction": {"parts": [{"text": instruccion}]},
        "contents": [{"role": "user", "parts": [{"text": texto}]}],
        "generationConfig": {"maxOutputTokens": 1024},
        "safetySettings": [{"category": c, "threshold": "BLOCK_LOW_AND_ABOVE" if fase != "universidad" else "BLOCK_MEDIUM_AND_ABOVE"}
                           for c in ("HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
                                     "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")],
    }
    req = urllib.request.Request(url, data=json.dumps(datos).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=25, context=firebase._ssl()) as r:
        res = json.loads(r.read().decode())
    partes = res["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in partes).strip() or None


def preguntar(texto, fase, contexto=None):
    texto = (texto or "").strip()[:LIMITE]
    if not texto:
        return {"estado": "vacio"}
    motivo, categoria = filtros.revisar_mensaje(texto, fase)
    if motivo != "ok":
        return {"estado": "bloqueado", "motivo": motivo, "categoria": categoria}
    aviso = ""
    if CONFIG.get("asistente_url"):                      # 1) IA en el servidor (recomendado)
        try:
            r = _preguntar_servidor(texto, contexto)
            if r.get("bloqueado"):
                return {"estado": "bloqueado", "motivo": r.get("motivo") or "tema", "categoria": None}
            if r.get("respuesta"):
                return {"estado": "ok", "respuesta": r["respuesta"], "origen": "servidor"}
            aviso = "La IA no devolvió respuesta. Te contesto con mis apuntes.\n"
        except Exception as e:   # noqa: BLE001
            aviso = f"No pude conectar con la IA ({_codigo(e)}). Te contesto con mis apuntes.\n"
    elif CONFIG.get("gemini_api_key"):                   # 2) Gemini directo (pruebas)
        try:
            resp = _preguntar_gemini_directo(texto, fase, contexto)
            if resp:
                return {"estado": "ok", "respuesta": resp, "origen": "gemini"}
            aviso = "La IA no devolvió respuesta. Te contesto con mis apuntes.\n"
        except Exception as e:   # noqa: BLE001
            aviso = f"No pude conectar con la IA ({_codigo(e)}). Te contesto con mis apuntes.\n"
    return {"estado": "ok", "respuesta": aviso + respuesta_local(texto, fase, contexto), "origen": "local"}
