"""Fase 5 (seguridad + medallas + entrega), sin Kivy: reglas de Firebase, nada sensible en el teléfono, medallas por etapa,
APK listo para compilar y 60 usuarios a la vez.   python pruebas/prueba_final.py"""
import concurrent.futures
import os
import re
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
from app import auth, firebase, progreso  # noqa: E402
from app.catalogo import (FASES, NOMBRES_MEDALLA_FASE, PREGUNTAS_POR_NIVEL, PUNTOS_BASE, carreras_de,  # noqa: E402
                          icono_medalla, medallas_posibles, temas_de, tipo_medalla)

total = 0


def ok(m):
    global total
    total += 1
    print("OK  ", m)


def leer(*ruta):
    return open(os.path.join(RAIZ, *ruta), encoding="utf-8").read()


# ---- 1. Medallas por etapa: 3 tipos por etapa + versión gris, y los nombres pedidos
for fase in FASES:
    for tipo in ("bronce", "plata", "oro"):
        assert os.path.exists(icono_medalla(fase, tipo)), (fase, tipo)
        assert NOMBRES_MEDALLA_FASE[fase][tipo]
    assert os.path.exists(icono_medalla(fase))
assert NOMBRES_MEDALLA_FASE["escuela"]["oro"] == "Arcoíris" and "Estrellita" in NOMBRES_MEDALLA_FASE["escuela"]["bronce"]
assert "Trofeo tech" in NOMBRES_MEDALLA_FASE["colegio"]["oro"]
assert "Laurel" in NOMBRES_MEDALLA_FASE["universidad"]["plata"] and NOMBRES_MEDALLA_FASE["universidad"]["oro"] == "Diamante"
assert "icono_medalla" in leer("app", "pantallas", "niveles.py") and "icono_medalla" in leer("app", "pantallas", "resultado.py")
ok("medallas: Escuela estrellita/arcoíris, Colegio trofeo tech, Universidad laurel/diamante (dibujos + versión gris)")

# ---- 2. Reglas de Firebase
reglas = leer("firestore.rules")
assert not re.search(r"allow\s+[^:]*(write|create|update|delete)[^:]*:\s*if\s+true", reglas)
assert re.search(r"match /asistente_uso/\{uid\}\s*\{\s*allow read, write: if false", reglas)
assert "allow read: if true" in reglas and reglas.count("allow read: if true") == 1        # solo las preguntas son públicas
assert "esDueno(uid)" in reglas and "affectedKeys().hasOnly(['puntos', 'medallas'])" in reglas
tope_puntos = int(re.search(r"puntos <= (\d+)", reglas).group(1))
tope_medallas = int(re.search(r"medallas <= (\d+)", reglas).group(1))
for fase in FASES:      # los topes de las reglas deben ser MAYORES que lo máximo posible en el juego (si no, se rechazaría a jugadores legítimos)
    max_p = sum(PREGUNTAS_POR_NIVEL * PUNTOS_BASE * n for c in carreras_de(fase) for td in temas_de(fase, c).values() for n in td["niveles"])
    max_m = sum(medallas_posibles(fase, c) for c in carreras_de(fase))
    assert max_p <= tope_puntos and max_m <= tope_medallas, (fase, max_p, max_m)
ok("reglas de Firebase: cada quien solo lo suyo, nada se escribe 'si true', topes mayores que el máximo del juego")

# ---- 3. Nada sensible en el teléfono
carpeta = tempfile.mkdtemp()
auth.iniciar(carpeta)
progreso.iniciar(carpeta)
exito, msg = auth.registrar("lucia_9", "lucia@correo.com", "01", "01", str(date.today().year - 25), "Clave1234", "Clave1234")
assert exito, msg
for nombre in os.listdir(carpeta):
    contenido = open(os.path.join(carpeta, nombre), encoding="utf-8", errors="ignore").read()
    assert "Clave1234" not in contenido and "lucia@correo.com" not in contenido, nombre
assert os.listdir(carpeta) == ["sesion.json"]
auth.cerrar_sesion()
assert os.listdir(carpeta) == []
cuerpo_perfil = str(estado.docs["usuarios/u1"])
assert "Clave1234" not in cuerpo_perfil and "password" not in cuerpo_perfil.lower()
codigo = "".join(leer("app", f) for f in os.listdir(os.path.join(RAIZ, "app")) if f.endswith(".py"))
assert "CREATE TABLE" not in codigo and "localStorage" not in codigo
ok("contraseña: va directo a Firebase Auth (que la guarda cifrada) y nunca queda en el teléfono ni en Firestore; al salir se borra todo")

# ---- 4. Para compilar el APK
spec = leer("buildozer.spec")
assert "INTERNET" in spec and "android.allow_backup = False" in spec and "kivy==2.3.0" in spec
assert all(x in spec for x in ("pillow", "certifi", "openssl", "sqlite3", "orientation = portrait"))
assert "functions" in spec and "pruebas" in spec and "gif" in spec and "ttf" in spec
assert "config_local.json" in leer(".gitignore")
assert os.path.exists(os.path.join(RAIZ, "main.py")) and os.path.exists(os.path.join(RAIZ, "data", "preguntas.json"))
ok("buildozer.spec listo: solo permiso de internet, sin copias de seguridad, con Pillow/certifi/openssl y sin carpetas de pruebas")

# ---- 5. Muchos usuarios a la vez (sobre el servidor simulado)
def un_usuario(i):
    correo = f"alumno{i}@correo.com"
    r = firebase.registrar_cuenta(correo, "Clave1234")
    s = firebase.iniciar_sesion(correo, "Clave1234")
    assert r["localId"] == s["localId"]
    return r["localId"]


with concurrent.futures.ThreadPoolExecutor(max_workers=30) as pool:
    ids = list(pool.map(un_usuario, range(60)))
assert len(set(ids)) == 60
ok("60 usuarios se registran e inician sesión al mismo tiempo sin errores y sin mezclarse")

servidor.shutdown()
print("\nTODO BIEN: %d comprobaciones finales." % total)
