"""Revisa el catálogo (carreras/semestres/materias), las preguntas y el sorteo, incluido el modo mixto del invitado.
Ejecutar:  python pruebas/prueba_catalogo.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

from app import preguntas, progreso  # noqa: E402
from app.catalogo import FASES, TEMA_MIXTO, semestres_de, temas_del_semestre  # noqa: E402
import validar_preguntas  # noqa: E402


def ok(mensaje):
    print("OK  ", mensaje)


# ---- 1. Las carreras y materias son EXACTAMENTE las pedidas
uni = FASES["universidad"]["carreras"]
assert [c["nombre"] for c in uni.values()] == ["Desarrollo de Software", "Diseño de Modas", "Arte Culinario",
                                               "Guía Nacional", "Marketing"]
esperado = {  # materias con preguntas por semestre (Prácticas y Titulación no llevan preguntas)
    "desarrollo_software": [5, 5, 4, 5, 2], "diseno_modas": [5, 5, 5, 5, 0],
    "arte_culinario": [5, 5, 4, 3, 0], "guia_nacional": [5, 5, 5, 3, 0], "marketing": [6, 5, 5, 4, 0]}
for clave, cantidades in esperado.items():
    reales = [len(temas_del_semestre("universidad", clave, n)) for n in range(1, 6)]
    assert reales == cantidades and list(semestres_de("universidad", clave)) == [1, 2, 3, 4, 5], (clave, reales)
nombres_sw = [v["nombre"] for v in temas_del_semestre("universidad", "desarrollo_software", 3).values()]
assert nombres_sw == ["Programación Web - Trabajo de Integración Curricular", "Programación Móvil",
                      "Fundamentos de Redes y Telecomunicaciones", "Expresión Oral y Escrita"]
assert "Prácticas Preprofesionales" in semestres_de("universidad", "arte_culinario")[1]["otros"]
assert semestres_de("universidad", "diseno_modas")[1]["otros"] == []      # Diseño de Modas: SIN prácticas
ok("5 carreras, 5 semestres cada una y materias exactas (Moda sin prácticas)")

# ---- 2. Formato obligatorio de TODAS las preguntas
errores, conteo, total = validar_preguntas.validar()
assert not errores, errores[:5]
ok(f"{total} preguntas válidas: 4 opciones, 'por qué' de cada una, fuente, sin lenguaje prohibido, catálogo coincide")

# ---- 3. Sorteo por materia: 5 distintas y reordenando el 'por qué' junto con las opciones
M = ("universidad", "desarrollo_software", "s1_matematica_discreta", 1)
for _ in range(30):
    juego = preguntas.obtener_preguntas(*M, 5)
    assert len(juego) == 5 and len({p["id"] for p in juego}) == 5
    for p in juego:
        assert p["por_que"][p["correcta"]] == p["explicacion"] and len(set(p["opciones"])) == 4
ok("cada partida trae 5 preguntas distintas y el 'por qué' sigue a su opción aunque se mezclen")

# ---- 4. Modo invitado: preguntas MEZCLADAS de todas las materias de la carrera elegida
progreso._vistas_invitado.clear()
for carrera in uni:
    banco = preguntas.banco("universidad", carrera, TEMA_MIXTO, 1)
    assert len(banco) >= 25 and {p["carrera"] for p in banco} == {carrera}
    assert len({p["materia"] for p in banco}) >= 5
    materias = set()
    for _ in range(6):
        juego = preguntas.obtener_preguntas("universidad", carrera, TEMA_MIXTO, 1, 5)
        assert len(juego) == 5 and len({p["id"] for p in juego}) == 5
        materias |= {p["materia"] for p in juego}
    assert len(materias) >= 4
for carrera in uni:                      # ninguna pregunta (por texto) se repite en el modo mixto
    banco = preguntas.banco("universidad", carrera, TEMA_MIXTO, 1)
    assert len({p["pregunta"] for p in banco}) == len(banco), carrera
    for _ in range(40):
        juego = preguntas.obtener_preguntas("universidad", carrera, TEMA_MIXTO, 1, 5)
        assert len({p["pregunta"] for p in juego}) == 5, carrera
assert progreso.puede_jugar("universidad", "marketing", TEMA_MIXTO, 1)
assert not progreso.puede_jugar("colegio", "informatica", TEMA_MIXTO, 1)
ok("invitado: cada carrera mezcla preguntas de varias materias (y solo de esa carrera)")

# ---- 5. Escuela y Colegio siguen igual
C = ("colegio", "informatica", "hardware", 1)
progreso._vistas_invitado.clear()
j1 = {p["id"] for p in preguntas.obtener_preguntas(*C, 5)}
j2 = {p["id"] for p in preguntas.obtener_preguntas(*C, 5)}
assert len(preguntas.banco(*C)) == 8 and len(j1 | j2) == 8
assert preguntas.ruta_imagen("../../etc/passwd") == "" and preguntas.ruta_imagen("escuela/../x.png") == ""
ok("Escuela y Colegio intactos; no repiten preguntas entre partidas")
print("\nTODO BIEN: catálogo, preguntas y modo mixto.")
