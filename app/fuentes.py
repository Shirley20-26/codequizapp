"""Tipografías de cada etapa. Los archivos .ttf van en assets/fonts (ver LEEME_FUENTES.md).
Si falta alguno, la app usa la letra por defecto (Roboto) y sigue funcionando."""
import os

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")

# nombre que usa la app -> prefijo de los archivos (Prefijo-Regular.ttf y Prefijo-Bold.ttf)
FAMILIAS = {
    "Fredoka": "Fredoka", "Baloo2": "Baloo2",                 # Escuela
    "Poppins": "Poppins", "Montserrat": "Montserrat",         # Colegio
    "Playfair": "PlayfairDisplay", "Merriweather": "Merriweather",   # Universidad
}
_registradas = set()


def archivos(prefijo, carpeta=None):
    """Devuelve (regular, negrita) si existen los archivos estáticos; si no, (None, None)."""
    carpeta = carpeta or CARPETA
    if not os.path.isdir(carpeta):
        return None, None
    regular = negrita = None
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.startswith(prefijo + "-") and nombre.lower().endswith("-regular.ttf"):
            regular = os.path.join(carpeta, nombre)
        if nombre.startswith(prefijo + "-") and nombre.lower().endswith("-bold.ttf"):
            negrita = os.path.join(carpeta, nombre)
    return regular, negrita


def registrar(carpeta=None):
    """Registra en Kivy las familias que se encuentren. Devuelve la lista de las registradas."""
    from kivy.core.text import LabelBase
    for clave, prefijo in FAMILIAS.items():
        regular, negrita = archivos(prefijo, carpeta)
        if regular:
            LabelBase.register(name=clave, fn_regular=regular, fn_bold=negrita or regular)
            _registradas.add(clave)
    return sorted(_registradas)


def nombre(familia):
    """Nombre de letra para usar en un widget (la familia si está registrada; si no, Roboto)."""
    return familia if familia in _registradas else "Roboto"
