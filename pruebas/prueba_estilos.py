"""Revisa las paletas y tipografías: claves completas, colores válidos y CONTRASTE legible (WCAG).
Ejecutar:  python pruebas/prueba_estilos.py"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import fuentes  # noqa: E402
from app.catalogo import ESTILOS  # noqa: E402
from app.colores import contraste  # noqa: E402

CLAVES = {"fondo", "fondo2", "titulo", "texto", "tarjeta", "borde", "boton", "texto_boton", "borde_boton", "boton2",
          "texto_boton2", "borde_boton2", "opciones", "texto_opcion", "borde_opcion", "barra", "barra_fondo",
          "error", "bien", "mal", "fuente_titulo", "fuente_texto", "tam_pregunta", "tam_opcion", "alto_opcion", "alto_fila"}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
problemas = []


def exigir(minimo, a, b, que, etapa):
    r = contraste(a, b)
    if r < minimo:
        problemas.append(f"{etapa}: {que} ({a} sobre {b}) tiene contraste {r:.1f}; mínimo {minimo}")


for etapa in ("escuela", "colegio", "universidad"):
    e = ESTILOS[etapa]
    assert CLAVES <= set(e), (etapa, CLAVES - set(e))
    for k, v in e.items():
        if isinstance(v, str) and k not in ("fuente_titulo", "fuente_texto"):
            assert v == "" or HEX.match(v), (etapa, k, v)
    assert len(e["opciones"]) == 4 and all(HEX.match(c) for c in e["opciones"])
    for fondo in (e["fondo"], e["fondo2"]):
        exigir(3, e["titulo"], fondo, "título", etapa)
        exigir(4.5, e["texto"], fondo, "texto", etapa)
        exigir(3, e["error"], fondo, "mensaje de error", etapa)
    exigir(3, e["titulo"], e["tarjeta"], "título en tarjeta", etapa)
    exigir(4.5, e["texto"], e["tarjeta"], "texto en tarjeta", etapa)
    exigir(4.5, e["texto_boton"], e["boton"], "botón principal", etapa)
    exigir(4.5, e["texto_boton2"], e["boton2"], "botón secundario", etapa)
    for c in e["opciones"]:
        exigir(4.5, e["texto_opcion"], c, "opción de respuesta", etapa)
    exigir(3, e["barra"], e["barra_fondo"], "barra de progreso", etapa)
print("OK   paletas completas y con colores válidos")
assert not problemas, "\n".join(problemas)
print("OK   contraste legible en las 3 etapas (texto sobre fondo, botones, opciones, tarjetas)")

# tipografías: se detectan solo los archivos estáticos Prefijo-Regular.ttf / Prefijo-Bold.ttf
with tempfile.TemporaryDirectory() as carpeta:
    for n in ("Fredoka-Regular.ttf", "Fredoka-Bold.ttf", "Montserrat[wght].ttf", "Baloo2-Regular.ttf"):
        open(os.path.join(carpeta, n), "wb").close()
    assert all(fuentes.archivos("Fredoka", carpeta))
    assert fuentes.archivos("Baloo2", carpeta)[0] and fuentes.archivos("Baloo2", carpeta)[1] is None
    assert fuentes.archivos("Montserrat", carpeta) == (None, None)       # las fuentes variables no sirven
    assert fuentes.archivos("Playfair", carpeta) == (None, None)
assert fuentes.archivos("Poppins")[0] and fuentes.archivos("Poppins")[1]   # Poppins viene incluida en la app
assert fuentes.nombre("Fredoka") == "Roboto"                               # sin registrar: letra por defecto
print("OK   las tipografías se detectan bien y, si falta una, se usa la letra por defecto")
print("\nTODO BIEN: paletas y tipografías.")
