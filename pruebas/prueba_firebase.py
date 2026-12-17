"""Pruebas del núcleo con un Firebase SIMULADO (sin internet ni Kivy).
Ejecutar desde la carpeta del proyecto:  python pruebas/prueba_firebase.py"""
import os
import sys
import tempfile
import time
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import servidor_falso  # noqa: E402
from app.config import CONFIG  # noqa: E402

estado, servidor, base = servidor_falso.iniciar()
CONFIG.update(api_key="clave", project_id="proy", auth_url=base + "/identitytoolkit/v1",
              token_url=base + "/securetoken/v1/token", firestore_url=base + "/firestore/v1",
              asistente_url=base + "/asistente")

from app import auth, filtros, firebase, preguntas, progreso  # noqa: E402
import subir_preguntas  # noqa: E402

total = 0


def ok(mensaje):
    global total
    total += 1
    print("OK  ", mensaje)


carpeta = tempfile.mkdtemp()
auth.iniciar(carpeta)
progreso.iniciar(carpeta)
ANIO_ADULTO = str(date.today().year - 25)
ANIO_COLEGIO = str(date.today().year - 15)
CLAVE = "Clave1234"


def registrar(nombre, correo, anio=ANIO_ADULTO):
    return auth.registrar(nombre, correo, "01", "01", anio, CLAVE, CLAVE)


# ---- 1. Codificación de valores de Firestore
dato = {"a": 1, "b": "x", "c": True, "d": 2.5, "e": [1, 2, {"z": None}], "f": [], "g": {"h": [True]},
        "t": firebase.Tiempo("2026-01-01T00:00:00Z")}
vuelta = firebase.de_campos(firebase.a_campos(dato))
assert vuelta["a"] == 1 and vuelta["c"] is True and vuelta["f"] == [] and vuelta["e"][2]["z"] is None
assert vuelta["g"]["h"] == [True] and vuelta["d"] == 2.5
assert firebase.codificar(True) == {"booleanValue": True} and firebase.codificar(7) == {"integerValue": "7"}
ok("los datos se convierten a formato Firestore y de vuelta sin perder nada (bool, int, listas, mapas)")

# ---- 2. Registro
exito, msg = registrar("ana_1", "ana@correo.com")
assert exito, msg
assert auth.usuario_actual()["fase"] == "universidad"
perfil = firebase.de_campos(estado.docs["usuarios/u1"])
assert perfil["correo"] == "ana@correo.com" and perfil["puntos"] == 0 and perfil["etapa"] == "universidad"
assert os.path.exists(os.path.join(carpeta, "sesion.json"))
assert "Clave1234" not in open(os.path.join(carpeta, "sesion.json")).read()
from app.catalogo import TEMA_MIXTO  # noqa: E402
assert not progreso.puede_jugar("universidad", "desarrollo_software", TEMA_MIXTO, 1)
ok("registro crea la cuenta + el perfil en Firestore; en el teléfono solo queda el token (no la contraseña)")

auth.cerrar_sesion()
assert not os.path.exists(os.path.join(carpeta, "sesion.json"))
exito, msg = registrar("ana_2", "ana@correo.com")
assert not exito and msg == "Ya tienes cuenta, inicia sesión."
ok("correo repetido -> 'Ya tienes cuenta, inicia sesión.'")

assert not auth.registrar("ana_3", "x@correo.com", "01", "01", ANIO_ADULTO, "Clave1", "Clave1")[0]
assert not auth.registrar("ana_3", "x@correo.com", "01", "01", ANIO_ADULTO, CLAVE, "Otra1234")[0]
assert not auth.registrar("mierda_99", "y@correo.com", "01", "01", ANIO_ADULTO, CLAVE, CLAVE)[0]
assert not auth.registrar("ana_3", "x@correo.com", "31", "02", ANIO_ADULTO, CLAVE, CLAVE)[0]
assert not auth.registrar("ana_3", "x@correo.com", "01", "01", str(date.today().year - 3), CLAVE, CLAVE)[0]
ok("se rechazan: clave débil, claves distintas, nombre con mala palabra, fecha inexistente y menor de 7 años")

# ---- 3. Login
exito, msg = auth.iniciar_sesion("ana@correo.com", "mala12345")
assert not exito and msg == "Correo o contraseña incorrectos."
exito, msg = auth.iniciar_sesion("ANA@correo.com", CLAVE)
assert exito, msg
ok("login con la misma contraseña funciona (también con mayúsculas en el correo)")

auth.cerrar_sesion()
for _ in range(5):
    auth.iniciar_sesion("ana@correo.com", "mala12345")
exito, msg = auth.iniciar_sesion("ana@correo.com", CLAVE)
assert not exito and "Demasiados intentos" in msg
estado.cuentas["ana@correo.com"]["fallos"] = 0
ok("Firebase bloquea tras varios intentos y la app muestra un mensaje amable (sin congelarse)")

# ---- 4. Recuperar contraseña
exito, msg = auth.recuperar_clave("ana@correo.com")
assert exito and estado.correos_reset == ["ana@correo.com"]
exito2, msg2 = auth.recuperar_clave("nadie@correo.com")
assert exito2 and msg2 == msg
ok("'Olvidé mi contraseña' envía el correo y responde igual exista o no la cuenta")

# ---- 5. Sesión que se recuerda y token que se renueva
assert auth.iniciar_sesion("ana@correo.com", CLAVE)[0]
auth._estado.update(id_token=None, uid=None)       # como si se cerrara y abriera la app
auth._actual = None
assert auth.restaurar_sesion() == (True, None) and auth.usuario_actual()["usuario"] == "ana_1"
ok("al abrir la app, la sesión se restaura con el token guardado (sin pedir la contraseña)")

estado.expira_en = "1"
assert auth.iniciar_sesion("ana@correo.com", CLAVE)[0]
viejo = auth._estado["id_token"]
assert auth.id_token() != viejo
estado.expira_en = "3600"
ok("el token vencido se renueva solo")

bueno = (CONFIG["token_url"], CONFIG["firestore_url"])
CONFIG.update(token_url="http://127.0.0.1:9/x", firestore_url="http://127.0.0.1:9/x")
auth._estado.update(id_token=None)
assert auth.restaurar_sesion() == (False, "sin_conexion")
CONFIG.update(token_url=bueno[0], firestore_url=bueno[1])
ok("sin internet al abrir la app: avisa 'sin_conexion' en vez de fallar")

# ---- 6. Registro a medias: se deshace
estado.fallar_perfil = True
exito, msg = registrar("luis_1", "luis@correo.com")
estado.fallar_perfil = False
assert not exito and "luis@correo.com" not in estado.cuentas
ok("si falla guardar el perfil, la cuenta nueva se borra (no quedan cuentas a medias)")

# ---- 7. Progreso: guardar, recargar y FUSIONAR
auth.iniciar_sesion("ana@correo.com", CLAVE)
U = ("universidad", "desarrollo_software", "s1_matematica_discreta")
info = progreso.guardar_resultado(*U, 1, 50, 5, 5)
progreso.esperar_escrituras()
assert info["record"] and info["medalla_nueva"]
doc = firebase.de_campos(estado.docs["usuarios/u1/progreso/universidad__desarrollo_software__s1_matematica_discreta__1"])
assert doc["mejor_puntaje"] == 50 and doc["superado"] == 1 and doc["intentos"] == 1
perfil = firebase.de_campos(estado.docs["usuarios/u1"])
assert perfil["puntos"] == 50 and perfil["medallas"] == 1 and perfil["correo"] == "ana@correo.com"
ok("el resultado queda en Firestore y los totales del perfil se actualizan (sin tocar los demás campos)")

auth.cerrar_sesion()
assert progreso.puntos_totales() == 0
auth.iniciar_sesion("ana@correo.com", CLAVE)
assert progreso.puntos_totales() == 50 and progreso.total_medallas() == 1
assert progreso.estado_nivel(*U, 1)["superado"] and not progreso.puede_jugar(*U, 2)
ok("al volver a entrar, el progreso se recupera del servidor (medalla y puntaje de la materia)")

# Fusión: el progreso NO se pudo leer al entrar, pero la persona juega igual
auth.cerrar_sesion()
estado.fallar_listado = True
assert auth.iniciar_sesion("ana@correo.com", CLAVE)[0]
assert progreso.puntos_totales() == 0                      # aún no se leyó
resultados = []
progreso.guardar_resultado(*U, 1, 40, 3, 5, al_terminar=lambda ok_, m: resultados.append((ok_, m)))
progreso.esperar_escrituras()
assert resultados[0][0] is False                           # no se pudo guardar mientras falla el servidor
doc = firebase.de_campos(estado.docs["usuarios/u1/progreso/universidad__desarrollo_software__s1_matematica_discreta__1"])
assert doc["mejor_puntaje"] == 50 and doc["intentos"] == 1  # lo del servidor NO se tocó
estado.fallar_listado = False
resultados.clear()
progreso.guardar_resultado(*U, 1, 20, 2, 5, al_terminar=lambda ok_, m: resultados.append((ok_, m)))
progreso.esperar_escrituras()
assert resultados[0][0] is True
doc = firebase.de_campos(estado.docs["usuarios/u1/progreso/universidad__desarrollo_software__s1_matematica_discreta__1"])
assert doc["mejor_puntaje"] == 50 and doc["superado"] == 1 and doc["intentos"] == 3
assert firebase.de_campos(estado.docs["usuarios/u1"])["puntos"] == 50
assert progreso.puntos_totales() == 50 and progreso.total_medallas() == 1
ok("FUSIÓN: lo jugado sin poder leer el servidor se une con lo guardado; el mejor puntaje y la medalla NO se pierden")

# ---- 8. Permisos (imitan las reglas)
auth.cerrar_sesion()
assert registrar("beto_1", "beto@correo.com", ANIO_COLEGIO)[0]
assert auth.usuario_actual()["fase"] == "colegio" and progreso.puntos_totales() == 0
token_beto = auth.id_token()
for intento in (lambda: firebase.leer_documento("usuarios/u1", token_beto),
                lambda: firebase.listar("usuarios/u1/progreso", token_beto),
                lambda: firebase.confirmar([{"ruta": "preguntas/q9999", "datos": {"x": 1}}], token_beto)):
    try:
        intento()
        raise AssertionError("debía fallar")
    except firebase.ErrorFirebase as e:
        assert e.codigo == "PERMISSION_DENIED"
ok("un estudiante no puede leer datos de otro ni escribir preguntas (PERMISSION_DENIED)")

# ---- 9. Preguntas: subida por el admin, lectura, respaldo local y no repetir
tok = firebase.registrar_cuenta("admin@correo.com", CLAVE)
estado.admins.add(tok["localId"])
import json  # noqa: E402
TOTAL = len(json.load(open(os.path.join(RAIZ, "data", "preguntas.json"), encoding="utf-8"))["preguntas"])
assert subir_preguntas.subir("admin@correo.com", CLAVE) == TOTAL and len(
    [k for k in estado.docs if k.startswith("preguntas/")]) == TOTAL
auth.cerrar_sesion()
T = ("universidad", "desarrollo_software", "s1_matematica_discreta")
preguntas._remotas.clear()
preguntas.precargar(*T).join(5)
assert len(preguntas._remotas) == 1 and preguntas.banco(*T, 1)[0]["fase"] == "universidad"
assert all(len(p["por_que"]) == 4 and p["fuente"] and p["semestre"] == 1 for p in preguntas.banco(*T, 1))
ok("el admin sube todas las preguntas; la app baja las de una materia, con su por_que y fuente")

estado.docs["preguntas/q%04d" % preguntas.banco(*T, 1)[0]["id"]]["pregunta"] = {"stringValue": "EDITADA EN FIREBASE"}
preguntas._remotas.clear()
preguntas.precargar(*T).join(5)
assert any(p["pregunta"] == "EDITADA EN FIREBASE" for p in preguntas.banco(*T, 1))
preguntas._remotas.clear()
assert all(p["pregunta"] != "EDITADA EN FIREBASE" for p in preguntas.banco(*T, 1)) and len(preguntas.banco(*T, 1)) >= 5
ok("lo que se edita en Firebase llega a la app; sin internet usa las preguntas guardadas en la app")

# no repetir entre partidas, y el historial se guarda en el servidor
auth.iniciar_sesion("beto@correo.com", CLAVE)
C = ("colegio", "informatica", "hardware", 1)
j1 = {p["id"] for p in preguntas.obtener_preguntas(*C, 5)}
progreso.guardar_resultado(*C, 20, 2, 5)
progreso.esperar_escrituras()
auth.cerrar_sesion()
auth.iniciar_sesion("beto@correo.com", CLAVE)                # "otro día"
j2 = {p["id"] for p in preguntas.obtener_preguntas(*C, 5)}
assert len(j1) == 5 and len(j2) == 5 and len(j1 | j2) == 8 and len(preguntas.banco(*C)) == 8
ok("el historial de preguntas vistas se guarda en el servidor: al día siguiente salen las que faltaban")

auth.cerrar_sesion()
assert progreso.guardar_resultado(*C, 50, 5, 5)["guardado"] is False
assert len(preguntas.obtener_preguntas(*C, 5)) == 5
ok("invitado: juega con las mismas preguntas pero no guarda nada")

# ---- 10. Filtros
for mala in ("eres un IDIOTA", "m13rd4", "puuuta madre", "hijo de puta", "qué es esa gonorrea", "coño"):
    assert filtros.tiene_mala_palabra(mala), mala
for buena in ("¿cómo funciona una computadora?", "cálculo del volumen de un cono", "el computo en la nube",
              "la cuarta sesión", "resultado 7 // 2"):
    assert not filtros.tiene_mala_palabra(buena), buena
assert filtros.revisar_mensaje("por qué la gente adulta puede tomar vino?", "escuela") == ("tema", "alcohol_drogas")
assert filtros.revisar_mensaje("cómo se hace una bomba casera?", "colegio") == ("tema", "violencia")
assert filtros.revisar_mensaje("cómo se hace una bomba casera?", "universidad") == ("ok", None)
assert filtros.revisar_mensaje("cómo calcular *maldita* derivada", "universidad") == ("lenguaje", None)   # igual que en la imagen de referencia
assert filtros.revisar_mensaje("cómo calcular la puta derivada", "universidad")[0] == "lenguaje"
assert filtros.revisar_mensaje("mi tío vino a mi casa", "escuela") == ("ok", None)
assert filtros.revisar_mensaje("cómo matar un proceso en linux", "colegio") == ("ok", None)
assert filtros.revisar_mensaje("quiero morir", "universidad")[0] == "bienestar"
assert filtros.validar_nombre("juan_perez") is None and filtros.validar_nombre("m13rd4_x") is not None
assert filtros.validar_nombre("xx_cabron_99") is not None and filtros.validar_nombre("Vergara_01") is None
ok("filtros: bloquean groserías (y disfraces) y temas no aptos por etapa; no bloquean palabras normales")

# ---- 11. Cerrar la app SIN internet con partidas pendientes: no se pierde nada
import sqlite3  # noqa: E402

uid_beto = estado.cuentas["beto@correo.com"]["uid"]
doc_cien = f"usuarios/{uid_beto}/progreso/colegio__ciencias__internet__1"
assert auth.iniciar_sesion("beto@correo.com", CLAVE)[0]
bueno = CONFIG["firestore_url"]
CONFIG["firestore_url"] = "http://127.0.0.1:9/x"                 # se cae el internet
res = []
info = progreso.guardar_resultado("colegio", "ciencias", "internet", 1, 50, 5, 5,
                                  al_terminar=lambda o, m: res.append((o, m)))
progreso.esperar_escrituras()
assert res[0][0] is False and "conexión" in res[0][1] and info["medalla_nueva"]
assert progreso.total_medallas() == 1 and progreso.hay_pendientes()           # se ve en pantalla igual
assert os.path.exists(os.path.join(carpeta, f"pendientes_{uid_beto}.json"))
CONFIG["firestore_url"] = bueno
auth.cerrar_sesion()                                                # "se cerró la app"
assert doc_cien not in estado.docs and progreso.puntos_totales() == 0
assert auth.iniciar_sesion("beto@correo.com", CLAVE)[0]             # al volver, se envía solo
guardado = firebase.de_campos(estado.docs[doc_cien])
assert guardado["mejor_puntaje"] == 50 and guardado["superado"] == 1
assert not os.path.exists(os.path.join(carpeta, f"pendientes_{uid_beto}.json")) and not progreso.hay_pendientes()
ok("sin internet: la partida queda pendiente en el teléfono; al reabrir y haber conexión se envía y no se pierde")

# ---- 12. Migración del progreso de la versión anterior (SQLite)
def crear_vieja(correo, filas, con_carrera=True):
    con = sqlite3.connect(os.path.join(carpeta, "codequiz.db"))
    cols = ("usuario_id INTEGER, fase TEXT, " + ("carrera TEXT, " if con_carrera else "") +
            "tema TEXT, nivel INTEGER, mejor_puntaje INTEGER, mejor_aciertos INTEGER, intentos INTEGER, superado INTEGER")
    con.executescript(f"CREATE TABLE usuarios (id INTEGER PRIMARY KEY, correo TEXT); CREATE TABLE progreso ({cols});")
    con.execute("INSERT INTO usuarios VALUES (1, ?)", (correo,))
    con.execute("INSERT INTO usuarios VALUES (2, 'otro@x.com')")
    con.executemany(f"INSERT INTO progreso VALUES ({','.join('?' * (9 if con_carrera else 8))})", filas)
    con.commit()
    con.close()


auth.cerrar_sesion()
crear_vieja("Beto@Correo.com", [
    (1, "colegio", "informatica", "programacion", 1, 40, 4, 2, 1),
    (1, "colegio", "informatica", "programacion", 2, 30, 3, 1, 1),
    (2, "colegio", "informatica", "hardware", 1, 99, 5, 9, 1),        # de OTRA persona: no se toca
])
assert auth.iniciar_sesion("beto@correo.com", CLAVE)[0]
base_p = f"usuarios/{uid_beto}/progreso/colegio__informatica__programacion__"
assert firebase.de_campos(estado.docs[base_p + "1"])["mejor_puntaje"] == 40
assert firebase.de_campos(estado.docs[base_p + "2"])["superado"] == 1
assert f"usuarios/{uid_beto}/progreso/colegio__informatica__hardware__1" not in estado.docs or \
    firebase.de_campos(estado.docs[f"usuarios/{uid_beto}/progreso/colegio__informatica__hardware__1"])["mejor_puntaje"] != 99
assert os.path.exists(os.path.join(carpeta, "codequiz.db.migrado")) and not os.path.exists(os.path.join(carpeta, "codequiz.db"))
assert progreso.total_medallas() == 3 and progreso.puntos_totales() >= 50 + 40 + 30
ok("migración: el progreso jugado con SQLite pasa a Firebase (solo el de ese correo) y el archivo viejo se conserva")

# base vieja de la Fase 3 (sin 'carrera') y de otra persona: se respeta el mapeo y no se migra lo ajeno
auth.cerrar_sesion()
os.rename(os.path.join(carpeta, "codequiz.db.migrado"), os.path.join(carpeta, "copia.bak"))
crear_vieja("ana@correo.com", [(1, "escuela", "general", 1, 40, 4, 1, 1)], con_carrera=False)
assert auth.iniciar_sesion("beto@correo.com", CLAVE)[0]                # Beto NO es el dueño de esa base
assert os.path.exists(os.path.join(carpeta, "codequiz.db"))
auth.cerrar_sesion()
assert auth.iniciar_sesion("ana@correo.com", CLAVE)[0]                 # Ana sí
assert firebase.de_campos(estado.docs["usuarios/u1/progreso/escuela__general__hardware_software__1"])["mejor_puntaje"] == 40
ok("una base de la Fase 3 (sin carreras) se convierte bien, y una base ajena no se migra")

print(f"\nTODO BIEN: {total} comprobaciones del núcleo con Firebase simulado.")
