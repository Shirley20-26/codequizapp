"""Preguntas: salen de Firestore (colección 'preguntas'). Si no hay internet o Firebase no está
configurado, se usan las del archivo data/preguntas.json que viene dentro de la app."""
import json
import os
import random
import re

from app import firebase, progreso
from app.catalogo import TEMA_MIXTO, fase_de_preguntas
from app.config import configurado
from app.hilos import en_hilo

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_PREGUNTAS = os.path.join(BASE, "data", "preguntas.json")
RUTA_IMAGENES = os.path.join(BASE, "assets", "img")
IMAGEN_VALIDA = re.compile(r"^[a-z_]+/[a-z0-9_]+\.(png|gif|jpg|jpeg)$")

_local = None
_remotas = {}   # (fase, carrera, tema, nivel) -> lista de preguntas bajadas de Firestore
_vistas_mixto = {}   # modo aleatorio: qué preguntas ya salieron (solo en memoria, no se guarda)
_cambios = {}   # id -> pregunta que el ADMINISTRADOR editó, creó o eliminó (activa=False). Pocas, y se bajan al abrir la app


def cargar_todas():
    """Las preguntas guardadas dentro de la app (respaldo sin internet)."""
    global _local
    if _local is None:
        with open(RUTA_PREGUNTAS, "r", encoding="utf-8") as archivo:
            _local = json.load(archivo)["preguntas"]
    return _local


def _normalizar(doc):
    p = dict(doc)
    p.setdefault("fase", p.get("etapa"))
    return p


def cargar_cambios():
    """Baja las preguntas editadas/creadas/eliminadas por el administrador (en segundo plano, al abrir la app).
    Así TODOS (también el invitado y sin gastar lecturas de más) ven los cambios sobre las preguntas de la app."""
    if not configurado():
        return None

    def trabajo():
        docs = firebase.consultar("preguntas", {"editada": True}, limite=1000)
        _cambios.clear()
        _cambios.update({d["id"]: _normalizar(d) for d in docs})

    return en_hilo(trabajo)


def registrar_cambio(doc):
    """El administrador acaba de guardar algo: este teléfono lo ve al instante."""
    _cambios[doc["id"]] = _normalizar(doc)


def _con_cambios(lista, coincide):
    """Aplica los cambios del administrador a una lista: cambia las editadas, quita las eliminadas, suma las nuevas."""
    ids = {p["id"] for p in lista}
    salida = []
    for p in lista:
        c = _cambios.get(p["id"])
        if c is None:
            salida.append(p)
        elif c.get("activa", True):
            salida.append(c)
    salida += [c for c in _cambios.values() if c["id"] not in ids and c.get("activa", True) and coincide(c)]
    return salida


def precargar(fase, carrera, tema):
    """Baja de Firestore las preguntas de un tema (todos sus niveles) en segundo plano."""
    if not configurado():
        return None

    def trabajo():
        docs = firebase.consultar("preguntas", {"etapa": fase, "carrera": carrera, "tema": tema})
        nuevas = {}
        for d in docs:
            p = _normalizar(d)
            if not p.get("activa", True):
                continue
            nuevas.setdefault((fase, carrera, tema, p["nivel"]), []).append(p)
        _remotas.update(nuevas)

    return en_hilo(trabajo)


def ruta_imagen(nombre):
    """Ruta del archivo de imagen de una pregunta ('' si no tiene o no existe)."""
    if not nombre or not IMAGEN_VALIDA.match(nombre):   # solo nombres simples: sin '..' ni rutas raras
        return ""
    ruta = os.path.join(RUTA_IMAGENES, *nombre.split("/"))
    gif = os.path.splitext(ruta)[0] + ".gif"      # si hay versión animada (GIF), se usa esa
    if os.path.exists(gif):
        return gif
    return ruta if os.path.exists(ruta) else ""


def banco(fase, carrera, tema, nivel):
    """Todas las preguntas de un nivel: de Firestore si ya se bajaron; si no, las de la app.
    En modo mixto (invitado) se usan las de TODAS las materias de la carrera, de la app (sin gastar lecturas)."""
    if tema == TEMA_MIXTO:
        origen = fase_de_preguntas(fase, carrera)     # Colegio-Yavirac usa las preguntas de esa carrera en Universidad
        base = [p for p in cargar_todas() if p["fase"] == origen and p["carrera"] == carrera]
        todas = _con_cambios(base, lambda c: c["fase"] == origen and c["carrera"] == carrera)
        salida, textos = [], set()
        for p in todas:
            # una materia compartida (p. ej. Emprendimiento) puede estar en dos semestres: no repetir la misma pregunta
            if p["pregunta"] not in textos:
                textos.add(p["pregunta"])
                salida.append(p)
        return salida
    clave = (fase, carrera, tema, nivel)
    base = _remotas.get(clave) or [p for p in cargar_todas()
                                   if p["fase"] == fase and p["carrera"] == carrera and p["tema"] == tema
                                   and p["nivel"] == nivel]
    return _con_cambios(base, lambda c: (c["fase"], c["carrera"], c["tema"], c["nivel"]) == clave)


def _con_opciones_mezcladas(pregunta):
    """Mezcla las opciones y reordena TAMBIÉN el 'por qué' de cada una (por_que)."""
    orden = list(range(len(pregunta["opciones"])))
    random.shuffle(orden)
    copia = dict(pregunta)
    copia["opciones"] = [pregunta["opciones"][i] for i in orden]
    copia["correcta"] = orden.index(pregunta["correcta"])
    if pregunta.get("por_que"):
        copia["por_que"] = [pregunta["por_que"][i] for i in orden]
    return copia


def hay_preguntas(fase, carrera, tema, nivel=1):
    """¿Esa materia ya tiene preguntas? (si no, la app muestra 'Próximamente')"""
    return len(banco(fase, carrera, tema, nivel)) > 0


def obtener_preguntas(fase, carrera, tema, nivel, cantidad=5):
    """'cantidad' preguntas distintas entre sí. Prefiere las que ESTE estudiante no ha visto
    (el historial se guarda en su progreso de Firestore); cuando se agotan, reinicia el historial."""
    todas = banco(fase, carrera, tema, nivel)
    clave = (fase, carrera, tema, nivel)
    vistas = _vistas_mixto.get(clave, set()) if tema == TEMA_MIXTO else progreso.vistas_de(clave)

    nuevas = [p for p in todas if p["id"] not in vistas]
    random.shuffle(nuevas)
    elegidas = nuevas[:cantidad]
    if len(elegidas) < cantidad:
        vistas = set()
        usadas = {p["id"] for p in elegidas}
        resto = [p for p in todas if p["id"] not in usadas]
        random.shuffle(resto)
        elegidas += resto[:cantidad - len(elegidas)]

    if tema == TEMA_MIXTO:
        _vistas_mixto[clave] = set(list(vistas | {p["id"] for p in elegidas})[-400:])
    else:
        progreso.fijar_vistas(clave, vistas | {p["id"] for p in elegidas})
    random.shuffle(elegidas)
    return [_con_opciones_mezcladas(p) for p in elegidas]
