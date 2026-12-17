"""Panel de administrador: la lógica (las pantallas están en app/pantallas/admin_*.py).

Quién es administrador: quien tiene un documento admins/<su uid> en Firestore (se crea A MANO en la consola de
Firebase, ver LEEME_ADMIN.md). La app solo MUESTRA el panel; lo que realmente protege los datos son las reglas de
Firebase (firestore.rules), que vuelven a comprobar el permiso en cada lectura y escritura.

Funciones: ver jugadores y su avance · bloquear/desbloquear · editar, crear y eliminar preguntas ·
contador de entradas como invitado · estadísticas · enviar correo para cambiar contraseña · registro de acciones."""
import datetime
from collections import Counter

from app import auth, filtros, firebase, preguntas
from app.catalogo import FASES, PREGUNTAS_POR_NIVEL, carreras_de, existe_nivel, temas_de
from app.config import configurado

_contada = False      # el invitado se cuenta una sola vez por cada vez que abre la app


class SinPermiso(Exception):
    pass


def _ahora():
    return datetime.datetime.now(datetime.timezone.utc)


def _token():
    usuario = auth.usuario_actual()
    if not usuario or not usuario.get("es_admin"):
        raise SinPermiso("Esta función es solo para administradores.")
    return auth.id_token()


# ----------------------------------------------------------------- registro de acciones
def auditar(accion, detalle=""):
    """Anota quién hizo qué (colección 'auditoria', visible en la consola de Firebase). Nunca interrumpe la acción."""
    usuario = auth.usuario_actual()
    if not usuario:
        return
    ahora = _ahora()
    try:
        firebase.crear_documento(
            "auditoria", ahora.strftime("%Y%m%dT%H%M%S%f") + "_" + usuario["id"][:6],
            {"admin": usuario["id"], "nombre": usuario["usuario"], "accion": accion, "detalle": str(detalle)[:300],
             "fecha": ahora.isoformat(timespec="seconds")}, auth.id_token())
    except firebase.ErrorFirebase:
        pass


# ----------------------------------------------------------------- jugadores
def listar_usuarios():
    token = _token()
    usuarios = firebase.listar("usuarios", token)
    for u in usuarios:
        u["uid"] = u["_id"]
        u["bloqueado"] = bool(u.get("bloqueado"))
    return sorted(usuarios, key=lambda u: (u.get("nombre") or "").lower())


def buscar(usuarios, texto):
    """Filtra por nombre o correo (sin importar mayúsculas ni tildes)."""
    q = filtros.normalizar(texto or "")
    if not q:
        return list(usuarios)
    return [u for u in usuarios if q in filtros.normalizar(f"{u.get('nombre', '')} {u.get('correo', '')}")]


def bloquear_usuario(uid, bloquear, motivo=""):
    """Bloquear: ya no puede entrar, guardar progreso ni usar el asistente. Desbloquear: todo vuelve a la normalidad."""
    token = _token()
    if uid == auth.usuario_actual()["id"]:
        raise ValueError("No puedes bloquear tu propia cuenta.")
    motivo = (motivo or "").strip()[:120] if bloquear else ""
    firebase.confirmar([{"ruta": f"usuarios/{uid}", "datos": {"bloqueado": bool(bloquear), "motivo_bloqueo": motivo},
                         "solo": ["bloqueado", "motivo_bloqueo"]}], token)
    auditar("bloquear" if bloquear else "desbloquear", f"{uid} {motivo}".strip())


def enviar_restablecer(correo):
    """Manda al jugador el correo de Firebase para que cambie su contraseña (el admin nunca ve contraseñas)."""
    token = _token()
    firebase.enviar_restablecer(correo)
    auditar("restablecer_clave", correo)
    return token is not None


def progreso_de(uid):
    """Resumen del avance de un jugador: niveles superados, intentos, puntos y detalle por materia/tema."""
    docs = firebase.listar(f"usuarios/{uid}/progreso", _token())
    temas = {}
    for d in docs:
        clave = (d.get("fase"), d.get("carrera"), d.get("tema"))
        t = temas.setdefault(clave, {"superados": 0, "jugados": 0, "intentos": 0, "puntos": 0})
        t["jugados"] += 1
        t["superados"] += 1 if d.get("superado") else 0
        t["intentos"] += d.get("intentos", 0)
        t["puntos"] += d.get("mejor_puntaje", 0)
    lineas = []
    for (fase, carrera, tema), t in sorted(temas.items(), key=lambda x: str(x[0])):
        info = temas_de(fase, carrera).get(tema, {}) if fase in FASES and carrera in carreras_de(fase) else {}
        t.update(fase=fase, carrera=carrera, tema=tema, nombre=info.get("nombre", str(tema)),
                 total=len(info.get("niveles", {})) or t["jugados"])
        lineas.append(t)
    return {"niveles_jugados": len(docs), "niveles_superados": sum(t["superados"] for t in lineas),
            "intentos": sum(t["intentos"] for t in lineas), "puntos": sum(t["puntos"] for t in lineas), "temas": lineas}


# ----------------------------------------------------------------- invitados y estadísticas
def registrar_visita_invitado():
    """Cuenta UNA entrada en modo invitado (solo suma 1 al contador del día; no se guarda ningún dato de la persona)."""
    global _contada
    if _contada or not configurado():
        return False
    _contada = True
    try:
        firebase.sumar_uno(f"estadisticas_invitados/{_ahora().date().isoformat()}", "total")
        return True
    except firebase.ErrorFirebase:
        return False


def estadisticas():
    token = _token()
    usuarios = listar_usuarios()
    dias = {d["_id"]: int(d.get("total", 0)) for d in firebase.listar("estadisticas_invitados", token)}
    hoy = _ahora().date()
    ultimos7 = {(hoy - datetime.timedelta(days=i)).isoformat() for i in range(7)}
    return {
        "jugadores": len(usuarios),
        "por_etapa": dict(Counter(u.get("etapa") for u in usuarios)),
        "bloqueados": sum(1 for u in usuarios if u["bloqueado"]),
        "puntos": sum(u.get("puntos", 0) for u in usuarios),
        "medallas": sum(u.get("medallas", 0) for u in usuarios),
        "invitados_hoy": dias.get(hoy.isoformat(), 0),
        "invitados_7_dias": sum(v for k, v in dias.items() if k in ultimos7),
        "invitados_total": sum(dias.values()),
    }


# ----------------------------------------------------------------- preguntas
CAMPOS_PREGUNTA = ("id", "carrera", "tema", "materia", "nivel", "pregunta", "opciones", "correcta", "explicacion",
                   "fuente", "imagen", "por_que", "semestre")


def preguntas_de(fase, carrera, tema, nivel):
    """Las preguntas de un nivel (las de la app + las del administrador), con 'eliminada' = True si está eliminada."""
    token = _token()
    por_id = {p["id"]: dict(p, eliminada=False) for p in preguntas.cargar_todas()
              if (p["fase"], p["carrera"], p["tema"], p["nivel"]) == (fase, carrera, tema, nivel)}
    for d in firebase.consultar("preguntas", {"etapa": fase, "carrera": carrera, "tema": tema, "nivel": nivel},
                                limite=500, token=token):
        p = dict(d, fase=d.get("etapa", fase))
        por_id[p["id"]] = dict(p, eliminada=not p.get("activa", True))
    return [por_id[k] for k in sorted(por_id)]


def validar_pregunta(p):
    """None si está bien; si no, el motivo en palabras simples."""
    fase, carrera, tema, nivel = p.get("fase"), p.get("carrera"), p.get("tema"), p.get("nivel")
    if fase not in FASES or not existe_nivel(fase, carrera, tema, nivel):
        return "Esa etapa/carrera/materia/nivel no existe."
    texto = (p.get("pregunta") or "").strip()
    if not 8 <= len(texto) <= 300:
        return "La pregunta debe tener entre 8 y 300 letras."
    ops = [(o or "").strip() for o in p.get("opciones", [])]
    if len(ops) != 4 or any(not o or len(o) > 120 for o in ops) or len(set(ops)) != 4:
        return "Escribe 4 opciones distintas (máximo 120 letras cada una)."
    if p.get("correcta") not in (0, 1, 2, 3):
        return "Elige cuál es la opción correcta."
    expl = (p.get("explicacion") or "").strip()
    if not 12 <= len(expl) <= 300:
        return "La explicación debe tener entre 12 y 300 letras."
    if not (p.get("fuente") or "").strip():
        return "Escribe la fuente (por ejemplo, el nombre del libro o la página web)."
    pq = [(x or "").strip() for x in p.get("por_que") or []]
    if fase == "universidad":
        if len(pq) != 4 or any(len(x) < 12 for i, x in enumerate(pq) if i != p["correcta"]):
            return "En Universidad escribe 'por qué' de las 3 opciones incorrectas (mínimo 12 letras cada una)."
    if any(filtros.tiene_mala_palabra(t) for t in [texto, expl] + ops + pq):
        return "Hay una palabra no permitida. Escribe con lenguaje respetuoso."
    if p.get("imagen") and not preguntas.ruta_imagen(p["imagen"]):
        return "Esa imagen no existe en la app (usa un nombre como colegio/hw_chip.png)."
    return None


def _documento(p, activa=True):
    """Convierte la pregunta al formato de Firestore (el campo 'fase' se guarda como 'etapa')."""
    info = temas_de(p["fase"], p["carrera"])[p["tema"]]
    doc = {k: p[k] for k in CAMPOS_PREGUNTA if p.get(k) not in (None, "", [])}
    doc["opciones"] = [o.strip() for o in p["opciones"]]
    doc["pregunta"], doc["explicacion"] = p["pregunta"].strip(), p["explicacion"].strip()
    doc["fuente"], doc["materia"] = p["fuente"].strip(), info["nombre"]
    if p["fase"] == "universidad":
        doc["semestre"] = info["semestre"]
        pq = [x.strip() for x in p["por_que"]]
        pq[p["correcta"]] = doc["explicacion"]            # el 'por qué' de la correcta ES la explicación
        doc["por_que"] = pq
    else:
        doc.pop("por_que", None)
    doc.update(etapa=p["fase"], activa=bool(activa), editada=True)
    return doc


def guardar_pregunta(p):
    """Crea (sin 'id') o edita (con 'id') una pregunta. Devuelve su id."""
    token = _token()
    error = validar_pregunta(p)
    if error:
        raise ValueError(error)
    if p.get("id"):
        doc = _documento(p)
        firebase.confirmar([{"ruta": f"preguntas/q{doc['id']:04d}", "datos": doc}], token)
        auditar("editar_pregunta", doc["id"])
    else:
        nuevo = max([x["id"] for x in preguntas.cargar_todas()]
                    + [d["id"] for d in firebase.consultar("preguntas", {"editada": True}, limite=1000, token=token)]
                    + [0]) + 1
        for _ in range(5):                    # si otro administrador tomó el mismo número, se prueba el siguiente
            doc = _documento(dict(p, id=nuevo))
            try:
                firebase.crear_documento("preguntas", f"q{nuevo:04d}", doc, token)
                break
            except firebase.ErrorFirebase as e:
                if e.codigo != "ALREADY_EXISTS":
                    raise
                nuevo += 1
        else:
            raise ValueError("No se pudo crear la pregunta. Intenta otra vez.")
        auditar("crear_pregunta", nuevo)
    preguntas.registrar_cambio(doc)
    return doc["id"]


def eliminar_pregunta(p, eliminar=True):
    """Eliminar = deja de salir en los quiz de TODOS (se puede restaurar con eliminar=False)."""
    token = _token()
    doc = _documento(p, activa=not eliminar)
    firebase.confirmar([{"ruta": f"preguntas/q{doc['id']:04d}", "datos": doc}], token)
    auditar("eliminar_pregunta" if eliminar else "restaurar_pregunta", doc["id"])
    preguntas.registrar_cambio(doc)
    return doc["id"]


def preguntas_por_nivel_ok(fase, carrera, tema, nivel):
    """¿Quedan al menos PREGUNTAS_POR_NIVEL activas en ese nivel? (aviso para el administrador)"""
    return len([p for p in preguntas_de(fase, carrera, tema, nivel) if not p["eliminada"]]) >= PREGUNTAS_POR_NIVEL


def mensaje_de_error(e):
    """Texto simple para mostrar en pantalla cuando algo falla."""
    if isinstance(e, (SinPermiso, ValueError)):
        return str(e)
    if isinstance(e, firebase.ErrorFirebase):
        return firebase.mensaje_amigable(e.codigo)
    return "Algo salió mal. Intenta otra vez."
