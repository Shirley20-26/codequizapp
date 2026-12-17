"""Fase 3, SIN abrir Kivy: toda pregunta con imagen apunta a un archivo que existe, cada etapa tiene sus imágenes
(Escuela con GIF animado), y la pantalla del quiz usa el widget que flota/rebota.  python pruebas/prueba_imagenes.py"""
import collections
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from PIL import Image  # noqa: E402

BASE = os.path.join(RAIZ, "assets", "img")
preguntas = json.load(open(os.path.join(RAIZ, "data", "preguntas.json"), encoding="utf-8"))["preguntas"]

import re  # noqa: E402
valida = re.compile(r"^[a-z_]+/[a-z0-9_]+\.(png|gif|jpg|jpeg)$")
sin_imagen = [p["id"] for p in preguntas if not p.get("imagen")]
assert not sin_imagen, f"preguntas sin imagen: {sin_imagen[:5]}"
malas = [p["imagen"] for p in preguntas if not valida.match(p["imagen"]) or not os.path.exists(os.path.join(BASE, p["imagen"]))]
assert not malas, f"imágenes que no existen: {malas[:5]}"
print("OK   las", len(preguntas), "preguntas tienen imagen y el archivo existe")

por_fase = collections.defaultdict(set)
for p in preguntas:
    por_fase[p["fase"]].add(p["imagen"])
print("OK   imágenes distintas:", {f: len(v) for f, v in por_fase.items()})

gifs = [f for f in os.listdir(os.path.join(BASE, "escuela")) if f.endswith(".gif")]
for g in gifs:
    im = Image.open(os.path.join(BASE, "escuela", g))
    assert getattr(im, "n_frames", 1) > 1, g + " no está animado"
print("OK   Escuela:", len(gifs), "GIF con varios cuadros (animados)")

kv = open(os.path.join(RAIZ, "kv", "quiz.kv"), encoding="utf-8").read()
assert "ImagenFlotante" in kv and "fuente_texto" in kv
base_py = open(os.path.join(RAIZ, "app", "pantallas", "base.py"), encoding="utf-8").read()
assert "Animation" in base_py and "out_bounce" in base_py and "repeat = True" in base_py
print("OK   el quiz usa ImagenFlotante (Animation con rebote infinito) y muestra la fuente abajo")
print("\nTODO BIEN: imágenes de la Fase 3.")
