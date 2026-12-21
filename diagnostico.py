"""Ayuda a saber POR QUÉ la app se cierra al abrir en un teléfono, sin cables ni computadora.
Al arrancar anota una marca; unos segundos después de que la app ya se ve, la borra. Si la marca sigue ahí
la próxima vez, la app se cerró durante el arranque: entonces se muestra qué quedó anotado (fallo del sistema,
errores de Python y el final del registro de Kivy). Solo usa la librería estándar de Python."""
import faulthandler
import os
import time

_archivo = None   # se deja abierto: faulthandler escribe aquí si la app se cae por un fallo nativo


def carpeta():
    return os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")


def _ruta(nombre):
    return os.path.join(carpeta(), nombre)


def _leer(ruta, ultimos=3000):
    try:
        with open(ruta, encoding="utf-8", errors="replace") as archivo:
            return archivo.read().strip()[-ultimos:]
    except OSError:
        return ""


def _log_kivy():
    """Final del registro de Kivy de la vez anterior (todavía no se importó kivy en esta vez).
    Está en una carpeta oculta (.kivy/logs), por eso se busca con os.walk y no con glob."""
    candidatos = []
    for base in (carpeta(), os.path.join(os.path.expanduser("~"), ".kivy")):
        for raiz, _carpetas, archivos in os.walk(base):
            if os.path.basename(raiz) == "logs":
                candidatos += [os.path.join(raiz, a) for a in archivos if a.startswith("kivy_") and a.endswith(".txt")]
    return _leer(max(candidatos, key=os.path.getmtime), 2500) if candidatos else ""


def informe_previo():
    """Texto con lo que se sabe si la última vez la app se cerró al arrancar; '' si todo estuvo bien."""
    if not os.path.exists(_ruta("arranque_en_curso.txt")):
        return ""
    partes = ["La app se cerró durante los primeros segundos de la última vez."]
    for titulo, texto in (("Fallo del sistema (faulthandler)", _leer(_ruta("fallo_nativo.txt"))),
                          ("Errores de Python", _leer(_ruta("errores_arranque.log"), 2500)),
                          ("Registro de Kivy (final)", _log_kivy())):
        if texto:
            partes.append(f"--- {titulo} ---\n{texto}")
    if len(partes) == 1:
        partes.append("(No quedó ningún detalle: el cierre ocurrió antes de que Python pudiera escribir nada.)")
    return "\n\n".join(partes)


def iniciar():
    """Anota que el arranque empezó y vigila fallos nativos (si la app se cae, queda el rastro en un archivo)."""
    global _archivo
    try:
        with open(_ruta("arranque_en_curso.txt"), "w", encoding="utf-8") as marca:
            marca.write(time.strftime("%Y-%m-%d %H:%M:%S"))
        _archivo = open(_ruta("fallo_nativo.txt"), "w", encoding="utf-8")
        faulthandler.enable(file=_archivo, all_threads=True)
    except Exception:   # noqa: BLE001  (el diagnóstico nunca debe impedir que la app abra)
        pass


def arranque_ok():
    """La app ya se ve y funciona: se borra la marca."""
    try:
        os.remove(_ruta("arranque_en_curso.txt"))
    except OSError:
        pass


def limpiar():
    """Borra la marca y los rastros (se llama después de mostrar el informe)."""
    for nombre in ("arranque_en_curso.txt", "fallo_nativo.txt", "errores_arranque.log"):
        try:
            os.remove(_ruta(nombre))
        except OSError:
            pass


def guardar_error(texto):
    try:
        with open(_ruta("errores_arranque.log"), "a", encoding="utf-8") as archivo:
            archivo.write(texto + "\n")
    except OSError:
        pass
