"""Datos de conexión con Firebase. Los valores reales van en config_local.json
(que NO se sube a git). Mira config_ejemplo.json y LEEME_FIREBASE.md."""
import json
import os

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG = {
    "api_key": "",          # Firebase > Configuración del proyecto > "Clave de API web"
    "project_id": "",       # el ID del proyecto, por ejemplo codequiz-1234
    "asistente_url": "",    # URL de la función del asistente (opcional, ver LEEME)
    "auth_url": "https://identitytoolkit.googleapis.com/v1",
    "token_url": "https://securetoken.googleapis.com/v1/token",
    "firestore_url": "https://firestore.googleapis.com/v1",
    "gemini_api_key": "",   # API key de Gemini (opcional, ver LEEME)
}


def _cargar():
    ruta = os.path.join(_BASE, "config_local.json")
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as archivo:
            CONFIG.update({k: v for k, v in json.load(archivo).items() if k in CONFIG})
    for clave in CONFIG:  # también se pueden dar por variables de entorno (útil en pruebas)
        valor = os.environ.get("CODEQUIZ_" + clave.upper())
        if valor:
            CONFIG[clave] = valor


_cargar()


def configurado():
    return bool(CONFIG["api_key"] and CONFIG["project_id"])
