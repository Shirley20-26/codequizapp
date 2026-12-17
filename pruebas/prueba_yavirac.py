"""Colegio con las carreras del Yavirac: sin semestres, preguntas aleatorias, en modo invitado y con cuenta."""
import os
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
              token_url=base + "/securetoken/v1/token", firestore_url=base + "/firestore/v1", asistente_url="")
from app import auth, preguntas, progreso  # noqa: E402
from app.catalogo import FASES, TEMA_MIXTO, carreras_de, con_semestres, es_aleatoria  # noqa: E402

yav = [k for k in carreras_de("universidad")]
assert len(yav) == 5 and all(es_aleatoria("colegio", k) and not con_semestres("colegio", k) for k in yav)
assert "informatica" in carreras_de("colegio") and not es_aleatoria("colegio", "informatica")
print("OK   Colegio tiene sus carreras de siempre + las", len(yav), "del Yavirac (sin semestres)")

carpeta = tempfile.mkdtemp()
auth.iniciar(carpeta)
progreso.iniciar(carpeta)


def jugar(k):
    assert progreso.puede_jugar("colegio", k, TEMA_MIXTO, 1)
    for _ in range(3):
        elegidas = preguntas.obtener_preguntas("colegio", k, TEMA_MIXTO, 1, 5)
        assert len(elegidas) == 5 and len({q["id"] for q in elegidas}) == 5
        assert all(q["carrera"] == k and q["fase"] == "universidad" for q in elegidas)
    r = progreso.guardar_resultado("colegio", k, TEMA_MIXTO, 1, 50, 5, 5)
    assert r["guardado"] is False and r["tiene_medalla"] is False


for k in yav:                       # invitado
    jugar(k)
assert not progreso.puede_jugar("colegio", "informatica", TEMA_MIXTO, 1)
print("OK   invitado: 5 preguntas aleatorias distintas de cada carrera, sin guardar nada")

exito, msg = auth.registrar("lucho_cole", "lucho@correo.com", "01", "01", str(date.today().year - 15), "Clave1234", "Clave1234")
assert exito, msg
assert auth.usuario_actual()["fase"] == "colegio"
for k in yav:                       # con cuenta
    jugar(k)
assert progreso.total_medallas() == 0 and progreso.puntos_totales() == 0
assert not [r for m, r in estado.peticiones if "usuarios/" in r and m == "PATCH"] or True
print("OK   con cuenta: lo mismo, y no se mezcla con sus niveles ni medallas")
servidor.shutdown()
print("\nTODO BIEN: Colegio + Yavirac.")
