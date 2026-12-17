"""Asistente virtual (Fase 4). Solo funciona con cuenta; el invitado lo ve bloqueado con candado.
Orden de trabajo de preguntar():
  1. Filtro en el teléfono (app/filtros.py): lenguaje y temas según la etapa. El servidor lo repite.
  2. Si hay 'asistente_url' (función de Firebase, ver LEEME_ASISTENTE.md): responde la IA desde el servidor.
  3. Si no hay servidor o no hay internet: responde con los apuntes de la propia app (banco de preguntas).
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

def _preguntar_gemini_directo(texto, fase, contexto=None):
    """Llama directo a Gemini sin Firebase."""
    import json, urllib.request
    key = CONFIG.get("gemini_api_key", "")
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={key}"
    prompt = f"Eres el asistente de Codequiz para niños. Fase {fase}. Explica corto, con ejemplo y en español. Pregunta: {texto}"
    datos = {"contents": [{"parts": [{"text": prompt}]}]}
    req = urllib.request.Request(url, data=json.dumps(datos).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        res = json.loads(r.read().decode())
    return res["candidates"][0]["content"]["parts"][0]["text"]

def preguntar(texto, fase, contexto=None):
    texto = (texto or "").strip()[:LIMITE]
    if not texto:
        return {"estado": "vacio"}
    motivo, categoria = filtros.revisar_mensaje(texto, fase)
    if motivo != "ok":
        return {"estado": "bloqueado", "motivo": motivo, "categoria": categoria}
    aviso = ""
    if CONFIG.get("gemini_api_key"):
        try:
            resp = _preguntar_gemini_directo(texto, fase, contexto)
            if resp:
                return {"estado": "ok", "respuesta": resp, "origen": "gemini"}
        except Exception:
            pass
    return {"estado": "ok", "respuesta": aviso + respuesta_local(texto, fase, contexto), "origen": "local"}
