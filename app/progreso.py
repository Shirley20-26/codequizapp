"""Progreso del estudiante en Firestore: usuarios/{uid}/progreso/{etapa__carrera__tema__nivel}.

Cómo funciona (en palabras simples):
- Al iniciar sesión se lee TODO el progreso una vez (son pocos documentos) y se guarda en memoria.
  Las pantallas leen de memoria: responden al instante y se gastan pocas lecturas de Firestore.
- Cada partida se anota en memoria y se envía a Firestore en segundo plano.
- Si no se pudo leer o guardar (sin internet), NADA se borra: lo jugado queda "pendiente" y la
  próxima vez que haya conexión se FUSIONA con lo del servidor:
      mejor puntaje = el mayor de los dos · medalla = si la tienes en cualquiera · intentos = se suman
"""
import json
import os
import sqlite3
import threading

from app import auth, firebase
from app.catalogo import (ELEGIR_FASE_REGISTRADO, ORDEN_FASES, TEMA_MIXTO, aprobado, carreras_de, es_aleatoria,
                          existe_nivel)
from app.hilos import en_hilo

MAX_VISTAS = 300
_cache = {}              # (fase, carrera, tema, nivel) -> dict (ver _vacia)
_cargado = False
_vistas_invitado = {}    # el invitado no guarda nada: solo se recuerda mientras la app está abierta
_candado = threading.RLock()
_escritura = threading.Lock()   # una sola escritura a la vez
_hilos = []
_carpeta = None          # carpeta privada de la app (para el archivo de pendientes)


def iniciar(carpeta):
    global _carpeta
    _carpeta = carpeta


def _usuario():
    return auth.usuario_actual()


def _vacia():
    # 'nuevos' = partidas jugadas aquí que todavía NO están confirmadas en el servidor
    return {"mejor_puntaje": 0, "mejor_aciertos": 0, "intentos": 0, "superado": 0, "vistas": [], "nuevos": 0}


def _doc_id(clave):
    return "__".join(str(x) for x in clave)


def _fusionar(remoto, local):
    """Une lo del servidor con lo jugado aquí sin perder nada."""
    if remoto is None:
        return dict(local)
    return {"mejor_puntaje": max(remoto["mejor_puntaje"], local["mejor_puntaje"]),
            "mejor_aciertos": max(remoto["mejor_aciertos"], local["mejor_aciertos"]),
            "intentos": remoto["intentos"] + local["nuevos"],
            "superado": int(bool(remoto["superado"] or local["superado"])),
            "vistas": list(dict.fromkeys(remoto["vistas"] + local["vistas"]))[-MAX_VISTAS:],
            "nuevos": local["nuevos"]}


# ---------------------------------------------------------------- carga
def cargar():
    """Lee el progreso del servidor y lo fusiona con lo pendiente. Si falla, no toca nada."""
    global _cargado
    usuario = _usuario()
    if usuario is None:
        return
    nuevo = {}
    for d in firebase.listar(f"usuarios/{usuario['id']}/progreso", auth.id_token()):   # puede fallar
        clave = (d["fase"], d["carrera"], d["tema"], d["nivel"])
        nuevo[clave] = {"mejor_puntaje": d.get("mejor_puntaje", 0), "mejor_aciertos": d.get("mejor_aciertos", 0),
                        "intentos": d.get("intentos", 0), "superado": int(d.get("superado", 0)),
                        "vistas": list(d.get("vistas", [])), "nuevos": 0}
    with _candado:
        for clave, local in _cache.items():
            if local["nuevos"] > 0:                       # lo jugado que aún no estaba guardado
                nuevo[clave] = _fusionar(nuevo.get(clave), local)
        _cache.clear()
        _cache.update(nuevo)
        _cargado = True


def limpiar():
    """Al cerrar sesión."""
    global _cargado
    with _candado:
        _cache.clear()
        _cargado = False


# ---------------------------------------------------------------- pendientes en el teléfono
# Solo guardan PUNTAJES de partidas aún no enviadas (nada personal). Se borran al enviarse.
def _ruta_pendientes(uid):
    return os.path.join(_carpeta, f"pendientes_{uid}.json") if _carpeta else None


def _guardar_pendientes(usuario):
    ruta = _ruta_pendientes(usuario["id"])
    if not ruta:
        return
    with _candado:
        filas = [{"clave": list(c), **e} for c, e in _cache.items() if e["nuevos"] > 0]
    if filas:
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(filas, archivo)
    elif os.path.exists(ruta):
        os.remove(ruta)


def _leer_pendientes(usuario):
    ruta = _ruta_pendientes(usuario["id"])
    if not ruta or not os.path.exists(ruta):
        return
    try:
        with open(ruta, encoding="utf-8") as archivo:
            filas = json.load(archivo)
    except (OSError, ValueError):
        return
    with _candado:
        for fila in filas:
            clave = tuple(fila.pop("clave"))
            if clave not in _cache:               # si ya está en memoria, no se cuenta dos veces
                _cache[clave] = {**_vacia(), **fila}


# Para quien ya jugó con la versión anterior (SQLite): una sola vez se pasa su progreso a Firebase.
_MAPA_VIEJO_COLEGIO = {1: "hardware", 2: "so_ofimatica", 3: "programacion"}
_MAPA_VIEJO_UNI = {"programacion": ("software", "programacion"), "bases_datos": ("software", "bases_datos"),
                   "redes": ("redes_ciber", "redes"), "seguridad": ("redes_ciber", "seguridad"),
                   "ia": ("ia_datos", "ia"), "hardware": ("computacion", "hardware")}


def _clave_vieja(fila, columnas):
    fase, tema, nivel = fila["fase"], fila["tema"], fila["nivel"]
    if "carrera" in columnas:
        return (fase, fila["carrera"], tema, nivel)
    if fase == "escuela":
        return (fase, "general", "hardware_software", nivel)
    if fase == "colegio":
        return (fase, "informatica", _MAPA_VIEJO_COLEGIO.get(nivel, "hardware"), 1)
    if fase == "universidad" and tema in _MAPA_VIEJO_UNI:
        carrera, nuevo_tema = _MAPA_VIEJO_UNI[tema]
        return (fase, carrera, nuevo_tema, nivel)
    return None


def _migrar_sqlite(usuario):
    """Si existe el codequiz.db de la versión anterior y tiene una cuenta con el MISMO correo,
    su progreso se agrega como pendiente (se envía a Firebase). El archivo viejo no se borra:
    se renombra a codequiz.db.migrado."""
    if not _carpeta:
        return 0
    vieja = os.path.join(_carpeta, "codequiz.db")
    if not os.path.exists(vieja):
        return 0
    cantidad = 0
    try:
        con = sqlite3.connect(f"file:{vieja}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        fila = con.execute("SELECT id FROM usuarios WHERE lower(correo) = ?", (usuario["correo"].lower(),)).fetchone()
        if fila is None:
            con.close()
            return 0                              # esa base es de otra persona: no se toca
        columnas = [c["name"] for c in con.execute("PRAGMA table_info(progreso)")]
        filas = con.execute("SELECT * FROM progreso WHERE usuario_id = ?", (fila["id"],)).fetchall()
        con.close()
    except sqlite3.Error:
        return 0
    with _candado:
        for f in filas:
            clave = _clave_vieja(f, columnas)
            if clave is None or not existe_nivel(*clave):
                continue
            viejo = {**_vacia(), "mejor_puntaje": f["mejor_puntaje"], "mejor_aciertos": f["mejor_aciertos"],
                     "intentos": max(1, f["intentos"]), "superado": int(bool(f["superado"])),
                     "nuevos": max(1, f["intentos"])}
            actual = _cache.get(clave)
            if actual is None:
                _cache[clave] = viejo
            else:                                  # ya había algo: se suman, nunca se pisa
                actual.update(mejor_puntaje=max(actual["mejor_puntaje"], viejo["mejor_puntaje"]),
                              mejor_aciertos=max(actual["mejor_aciertos"], viejo["mejor_aciertos"]),
                              superado=int(bool(actual["superado"] or viejo["superado"])),
                              intentos=actual["intentos"] + viejo["intentos"],
                              nuevos=actual["nuevos"] + viejo["nuevos"])
            cantidad += 1
    _guardar_pendientes(usuario)                 # primero se asegura en el teléfono...
    try:
        os.replace(vieja, vieja + ".migrado")    # ...y luego se marca como migrado
    except OSError:
        pass
    return cantidad


def _al_entrar():
    """Se ejecuta al iniciar sesión: recupera pendientes, migra lo viejo, lee el servidor y envía."""
    usuario = _usuario()
    _leer_pendientes(usuario)
    _migrar_sqlite(usuario)
    cargar()                 # si falla, lo pendiente queda en memoria y en el archivo
    _escribir(usuario)


auth.registrar_observador(_al_entrar, limpiar)


def esperar_escrituras():
    """Solo para pruebas: espera a que terminen las escrituras en segundo plano."""
    for h in list(_hilos):
        h.join(timeout=10)


# ---------------------------------------------------------------- reglas de acceso
def fases_disponibles():
    usuario = _usuario()
    if usuario is None:
        return list(ORDEN_FASES)
    if not ELEGIR_FASE_REGISTRADO:
        return [usuario["fase"]]
    return list(ORDEN_FASES[: ORDEN_FASES.index(usuario["fase"]) + 1])


def nivel_desbloqueado(fase, carrera, tema, nivel):
    if nivel <= 1:
        return True
    return estado_nivel(fase, carrera, tema, nivel - 1)["superado"]


def puede_jugar(fase, carrera, tema, nivel):
    if tema == TEMA_MIXTO:    # preguntas aleatorias de toda la carrera: invitado en Universidad, o carreras Yavirac de Colegio
        if carrera not in carreras_de(fase) or nivel != 1:
            return False
        if es_aleatoria(fase, carrera):
            return fase in fases_disponibles()
        return _usuario() is None and fase == "universidad"
    if fase not in fases_disponibles() or not existe_nivel(fase, carrera, tema, nivel):
        return False
    return nivel_desbloqueado(fase, carrera, tema, nivel)


# ---------------------------------------------------------------- lectura
def estado_nivel(fase, carrera, tema, nivel):
    e = _cache.get((fase, carrera, tema, nivel)) if _usuario() else None
    if not e or not e["intentos"]:
        return {"superado": False, "mejor_puntaje": 0, "mejor_aciertos": 0, "intentos": 0}
    return {"superado": bool(e["superado"]), "mejor_puntaje": e["mejor_puntaje"],
            "mejor_aciertos": e["mejor_aciertos"], "intentos": e["intentos"]}


def puntos_totales():
    with _candado:
        return sum(e["mejor_puntaje"] for e in _cache.values()) if _usuario() else 0


def total_medallas():
    with _candado:
        return sum(1 for e in _cache.values() if e["superado"]) if _usuario() else 0


def medallas_del_tema(fase, carrera, tema):
    if not _usuario():
        return 0
    with _candado:
        return sum(1 for (f, c, t, _), e in _cache.items() if (f, c, t) == (fase, carrera, tema) and e["superado"])


def medallas_de_carrera(fase, carrera):
    if not _usuario():
        return 0
    with _candado:
        return sum(1 for (f, c, _, _), e in _cache.items() if (f, c) == (fase, carrera) and e["superado"])


def hay_pendientes():
    with _candado:
        return any(e["nuevos"] > 0 for e in _cache.values())


# ---------------------------------------------------------------- preguntas ya vistas
def vistas_de(clave):
    if _usuario():
        return set(_cache.get(clave, {}).get("vistas", []))
    return set(_vistas_invitado.get(clave, set()))


def fijar_vistas(clave, ids):
    ids = list(ids)[-MAX_VISTAS:]
    if _usuario():
        with _candado:
            _cache.setdefault(clave, _vacia())["vistas"] = ids
    else:
        _vistas_invitado[clave] = set(ids)


# ---------------------------------------------------------------- escritura
def _escribir(usuario):
    """Envía a Firestore TODO lo pendiente (varios niveles + los totales) en una sola operación."""
    with _escritura:                      # un solo envío a la vez
        if not _cargado:
            cargar()                      # si el servidor sigue sin responder, falla sin perder nada
        with _candado:
            pendientes = {c: dict(e) for c, e in _cache.items() if e["nuevos"] > 0}
        if not pendientes:
            return
        uid = usuario["id"]
        escrituras = []
        for (fase, carrera, tema, nivel), e in pendientes.items():
            escrituras.append({"ruta": f"usuarios/{uid}/progreso/{_doc_id((fase, carrera, tema, nivel))}",
                               "datos": {"fase": fase, "carrera": carrera, "tema": tema, "nivel": nivel,
                                         "mejor_puntaje": e["mejor_puntaje"], "mejor_aciertos": e["mejor_aciertos"],
                                         "intentos": e["intentos"], "superado": int(e["superado"]),
                                         "vistas": e["vistas"]}})
        escrituras.append({"ruta": f"usuarios/{uid}", "datos": {"puntos": puntos_totales(), "medallas": total_medallas()},
                           "solo": ["puntos", "medallas"]})
        firebase.confirmar(escrituras, auth.id_token())
        with _candado:                    # ya están en el servidor: dejan de estar pendientes
            for clave, e in pendientes.items():
                _cache[clave]["nuevos"] = max(0, _cache[clave]["nuevos"] - e["nuevos"])
        _guardar_pendientes(usuario)


def guardar_resultado(fase, carrera, tema, nivel, puntos, aciertos, total, al_terminar=None):
    """Registra la partida. Devuelve de inmediato:
      superado, tiene_medalla, medalla_nueva, record, guardado.
    El envío a Firestore ocurre en segundo plano; al_terminar(ok, mensaje) avisa cómo salió."""
    superado_ahora = aprobado(aciertos, total)
    usuario = _usuario()
    if usuario is None or tema == TEMA_MIXTO or not puede_jugar(fase, carrera, tema, nivel):   # el modo aleatorio no guarda
        return {"guardado": False, "superado": superado_ahora, "tiene_medalla": False,
                "medalla_nueva": False, "record": False}

    clave = (fase, carrera, tema, nivel)
    with _candado:
        e = _cache.setdefault(clave, _vacia())
        mejor_anterior, ya_tenia = e["mejor_puntaje"], bool(e["superado"])
        record = puntos > mejor_anterior
        e["mejor_puntaje"] = max(mejor_anterior, puntos)
        e["mejor_aciertos"] = max(e["mejor_aciertos"], aciertos)
        e["intentos"] += 1
        e["nuevos"] += 1
        e["superado"] = int(ya_tenia or superado_ahora)
    _guardar_pendientes(usuario)          # por si se cierra la app antes de poder enviarlo

    def listo(_resultado, error):
        if al_terminar:
            al_terminar(error is None,
                        None if error is None else firebase.mensaje_amigable(getattr(error, "codigo", "ERROR")))

    _hilos.append(en_hilo(lambda: _escribir(usuario), listo))
    return {"guardado": True, "superado": superado_ahora, "tiene_medalla": ya_tenia or superado_ahora,
            "medalla_nueva": superado_ahora and not ya_tenia, "record": record}
