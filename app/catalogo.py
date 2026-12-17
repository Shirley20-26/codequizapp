# El "mapa" del juego: etapa -> carrera -> tema -> niveles, y el aspecto de cada etapa.
# Para agregar un tema o un nivel: se agrega aquí y sus preguntas en data/preguntas.json
# (con los mismos nombres de fase, carrera, tema y nivel).

PREGUNTAS_POR_NIVEL = 5   # preguntas por partida
PUNTOS_BASE = 10          # puntos por acierto; se multiplica por el número de nivel

# Si es True, un usuario registrado puede elegir su etapa o una MENOR a la suya
# (nunca una mayor). Si es False, juega solo la que le toca por su edad.
ELEGIR_FASE_REGISTRADO = False

ORDEN_FASES = ("escuela", "colegio", "universidad")


# Seguridad: True = el teléfono recuerda la sesión (solo un token renovable, NUNCA la contraseña).
# False = cada vez que abran la app deben iniciar sesión; no queda nada de la cuenta en el teléfono.
GUARDAR_SESION_EN_TELEFONO = True
TEMA_MIXTO = "mixto"   # modo invitado: preguntas mezcladas de TODA la carrera

PP = "Prácticas Preprofesionales"
# carrera -> (nombre, [ (materias con preguntas, otros sin preguntas) por semestre 1..5 ])
_CARRERAS_UNI = {
    "desarrollo_software": ("Desarrollo de Software", [
        (["Matemática Discreta", "Ofimática", "Base de Datos", "Análisis y Diseño de Sistemas",
          "Fundamentos de Programación"], [PP]),
        (["Base de Datos Avanzadas", "Metodología de Desarrollo de Software", "Programación Orientada a Objetos",
          "Estadística Descriptiva", "Realidad Socioeconómica, Cultural y Ambiental"], [PP]),
        (["Programación Web - Trabajo de Integración Curricular", "Programación Móvil",
          "Fundamentos de Redes y Telecomunicaciones", "Expresión Oral y Escrita"], [PP]),
        (["Emprendimiento", "Programación Web Avanzada - Trabajo de Integración Curricular", "Diseño de Interfaz",
          "Métricas de Calidad del Software", "Tendencias Actuales de Desarrollo de Software"], [PP]),
        (["Ética Profesional", "Emprendimiento"], ["Proyecto de Titulación", PP]),
    ]),
    "diseno_modas": ("Diseño de Modas", [
        (["Técnicas de Representación y Figurines", "Patronaje y Confección Femenina", "Historia de la Moda",
          "Comunicación Oral y Escrita", "Ofimática"], []),
        (["Ilustración Digital de Moda", "Diseño Creativo e Innovación", "Técnicas de Representación de Moda",
          "Patronaje y Confección Infantil", "Investigación del Mercado Moda"], []),
        (["Marketing y Comunicación Digital de Moda", "Procesos", "Patronaje Digital I",
          "Patronaje y Confección Masculino", "Administración y Costos"], []),
        (["Patronaje Digital II", "Industrialización de la Moda y Calidad", "Alta Costura", "Emprendimiento",
          "Desarrollo de Proyectos de Moda"], []),
        ([], ["Titulación"]),
    ]),
    "arte_culinario": ("Arte Culinario", [
        (["Ofimática", "Panadería", "Seguridad e Higiene Alimentaria", "Bases de Producción Culinaria",
          "Patrimonio Gastronómico del Ecuador"], [PP]),
        (["Nutrición y Planificación de Menús", "Bares y Restaurantes", "Producción Culinaria", "Cocina Ecuatoriana I",
          "Panadería del Ecuador"], [PP]),
        (["Cocina Ecuatoriana II", "Bases de Repostería y Pastelería", "Emprendimiento",
          "Operación y Control de A&B"], [PP]),
        (["Repostería y Pastelería", "Cocina de Volumen y Eventos", "Cocina Ecuatoriana de Vanguardia"],
         ["Integración Curricular", PP]),
        ([], ["Titulación", PP]),
    ]),
    "guia_nacional": ("Guía Nacional", [
        (["Historia del Ecuador", "Patrimonio Turístico del Ecuador", "Ofimática", "Geografía Turística del Ecuador",
          "Ecología del Ecuador"], [PP]),
        (["Antropología y Arte Ecuatoriano", "Diseño de Rutas y Guiones Turísticos", "Comunicación Social",
          "Psicología de Grupos Turísticos", "Áreas Protegidas del Ecuador"], [PP]),
        (["Educación e Interpretación Ambiental", "Cartografía", "Tecnologías y Equipos Aplicados a la Guianza",
          "Técnicas de Guianza", "Emprendimiento"], [PP]),
        (["Flora del Ecuador", "Sociología y Sostenibilidad del Turismo", "Protocolos de Guianza Turística"], [PP]),
        ([], ["Titulación", PP]),
    ]),
    "marketing": ("Marketing", [
        (["Fundamentos del Marketing", "Ética, Legislación y Responsabilidad Social", "Ofimática",
          "Diseño de Brand Content", "Técnicas de Copywriting", "Neuromarketing Digital y User Experience"], [PP]),
        (["Investigación de Mercado", "Soft Skill en Marketing Digital", "Posicionamiento Orgánico SEO", "E-Branding",
          "Estrategia SEM y Publicidad Digital"], [PP]),
        (["Marketing Estratégico y E-Business", "Investigación Científica y Aplicada",
          "Presupuesto y Planificación Estratégica", "Community Management", "Diseño y Producción Audiovisual"], [PP]),
        (["Emprendimiento", "Ciencia de Datos y Analítica Web", "Social Media Marketing",
          "E-Commerce y Tiendas Virtuales"], [PP]),
        ([], ["Titulación", PP]),
    ]),
}


def slug(texto):
    """'Programación Web - X' -> 'programacion_web_x' (clave estable de una materia)."""
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def _construir_universidad():
    carreras = {}
    for clave, (nombre, semestres) in _CARRERAS_UNI.items():
        temas, sems = {}, {}
        for n, (materias, otros) in enumerate(semestres, start=1):
            sems[n] = {"otros": otros}
            for m in materias:
                temas[f"s{n}_{slug(m)}"] = {"nombre": m, "semestre": n, "niveles": {1: "Preguntas de la materia"}}
        carreras[clave] = {"nombre": nombre, "con_semestres": True, "semestres": sems, "temas": temas}
    return {"nombre": "Universidad", "edades": "18 años en adelante", "con_carreras": True, "carreras": carreras}


_UNIVERSIDAD = _construir_universidad()


FASES = {
    "escuela": {
        "nombre": "Escuela",
        "edades": "7 a 11 años",
        "con_carreras": False,
        "carreras": {
            "general": {
                "nombre": "Escuela",
                "temas": {
                    "hardware_software": {
                        "nombre": "Hardware y software",
                        "niveles": {
                            1: "Conoce tu computadora",
                            2: "Programas y apps",
                            3: "Hardware y software juntos",
                        },
                    },
                },
            },
        },
    },
    "colegio": {
        "nombre": "Colegio",
        "edades": "12 a 17 años",
        "con_carreras": True,
        "carreras": {
            "informatica": {
                "nombre": "Informática",
                "temas": {
                    "hardware": {
                        "nombre": "Hardware y soporte técnico",
                        "niveles": {1: "Componentes", 2: "Mantenimiento y soporte"},
                    },
                    "so_ofimatica": {
                        "nombre": "Sistemas operativos y ofimática",
                        "niveles": {1: "Conceptos básicos", 2: "Uso práctico"},
                    },
                    "programacion": {
                        "nombre": "Programación básica",
                        "niveles": {1: "Primeros pasos", 2: "Control de flujo"},
                    },
                },
            },
            "ciencias": {
                "nombre": "Ciencias",
                "temas": {
                    "internet": {
                        "nombre": "Internet y seguridad digital",
                        "niveles": {1: "Navega seguro", 2: "Protege tu información"},
                    },
                    "herramientas": {
                        "nombre": "Herramientas digitales",
                        "niveles": {1: "Ofimática y nube", 2: "Investigar y citar"},
                    },
                },
            },
        },
    },
    "universidad": _UNIVERSIDAD,
}

# Colegio también incluye las carreras del Yavirac: SIN semestres, solo preguntas ALEATORIAS de toda la carrera
# (salen de las preguntas de esa misma carrera en Universidad). Sin niveles ni medallas.
for _clave, _carrera in FASES["universidad"]["carreras"].items():
    FASES["colegio"]["carreras"][_clave] = {"nombre": _carrera["nombre"], "aleatorio": True,
                                    "preguntas_de": "universidad", "temas": {}}


def es_aleatoria(fase, carrera):
    return bool(FASES.get(fase, {}).get("carreras", {}).get(carrera, {}).get("aleatorio"))


def fase_de_preguntas(fase, carrera):
    """De qué etapa salen las preguntas de esa carrera (las de Colegio-Yavirac salen de Universidad)."""
    return FASES[fase]["carreras"][carrera].get("preguntas_de", fase)


# Animación de las imágenes de las preguntas (Fase 3): cuánto suben/bajan, cuánto tarda y cómo rebotan.
ANIMACION_IMAGEN = {
    "escuela": {"alto": 14, "seg": 0.7, "rebote": True},        # tierna: salta y rebota
    "colegio": {"alto": 8, "seg": 1.0, "rebote": True},         # tech: flota con rebote suave
    "universidad": {"alto": 5, "seg": 1.6, "rebote": False},    # elegante: flota despacio
}

# ---------------------------------------------------------------------------
# GAMAS DE COLOR Y TIPOGRAFÍAS (sacadas de las imágenes de referencia)
#   Escuela: amarillo + celeste      Colegio: turquesa + azul + naranja      Universidad: morado + dorado
# fondo -> fondo2 es un degradado vertical (arriba -> abajo). Si un color de borde está vacío, no hay borde.
# ---------------------------------------------------------------------------
ESTILOS = {
    "escuela": {
        "fondo": "#FFEFA3", "fondo2": "#7CC6F5",
        "titulo": "#0B3D91", "texto": "#0B2A6F", "tarjeta": "#FFE58A", "borde": "",
        "boton": "#FFD84A", "texto_boton": "#0B2A6F", "borde_boton": "#E0B400",
        "boton2": "#6CB6F2", "texto_boton2": "#0B2A6F", "borde_boton2": "#3F8FD6",
        "opciones": ["#FFD84A", "#FFA8B8", "#6CB6F2", "#8FDDB0"], "texto_opcion": "#0B2A6F", "borde_opcion": "",
        "barra": "#FFD84A", "barra_fondo": "#2872BC",
        "error": "#B42318", "bien": "#22A55B", "mal": "#E5484D",
        "fuente_titulo": "Fredoka", "fuente_texto": "Baloo2",
        "tam_pregunta": 24, "tam_opcion": 20, "alto_opcion": 64, "alto_fila": 84,
    },
    "colegio": {
        "fondo": "#0A2A55", "fondo2": "#0E6A8A",
        "titulo": "#FFFFFF", "texto": "#D9F3FF", "tarjeta": "#0F3D75", "borde": "#19C3C0",
        "boton": "#FF8A2B", "texto_boton": "#0B2B57", "borde_boton": "",
        "boton2": "#19C3C0", "texto_boton2": "#0B2B57", "borde_boton2": "",
        "opciones": ["#123F7A", "#123F7A", "#123F7A", "#123F7A"], "texto_opcion": "#FFFFFF", "borde_opcion": "#19C3C0",
        "barra": "#FF8A2B", "barra_fondo": "#07213F",
        "error": "#FFB4A8", "bien": "#22C97A", "mal": "#FF5C5C",
        "fuente_titulo": "Poppins", "fuente_texto": "Montserrat",
        "tam_pregunta": 21, "tam_opcion": 16, "alto_opcion": 58, "alto_fila": 68,
    },
    "universidad": {
        "fondo": "#2A1B6B", "fondo2": "#150C45",
        "titulo": "#F0CF7A", "texto": "#E7DEFF", "tarjeta": "#4B3A94", "borde": "#F0CF7A",
        "boton": "#F0CF7A", "texto_boton": "#2A1B6B", "borde_boton": "",
        "boton2": "#4A38A0", "texto_boton2": "#FFFFFF", "borde_boton2": "#F0CF7A",
        "opciones": ["#4A38A0", "#4A38A0", "#4A38A0", "#4A38A0"], "texto_opcion": "#FFFFFF", "borde_opcion": "#F0CF7A",
        "barra": "#F0CF7A", "barra_fondo": "#6A55C8",
        "error": "#FDA4AF", "bien": "#2FBF71", "mal": "#E5484D",
        "fuente_titulo": "Playfair", "fuente_texto": "Merriweather",
        "tam_pregunta": 20, "tam_opcion": 16, "alto_opcion": 56, "alto_fila": 64,
    },
}
# Pantallas sin etapa todavía (inicio, login, registro): usan la gama "tech" de Colegio.
ESTILOS["marca"] = ESTILOS["colegio"]

COLORES_MEDALLA = {
    "bronce": (0.71, 0.09, 0.62, 1),   # #B5179E
    "plata": (0.75, 0.77, 0.82, 1),    # gris
    "oro": (0.54, 0.36, 0.96, 1),      # #8B5CF6
}
NOMBRES_MEDALLA = {"bronce": "Bronce", "plata": "Plata", "oro": "Oro"}

# Medallas por etapa (Fase 5): dibujos en assets/img/medallas/<etapa>_<tipo>.png (y <etapa>_bloqueada.png)
NOMBRES_MEDALLA_FASE = {
    "escuela": {"bronce": "Estrellita", "plata": "Estrellita brillante", "oro": "Arcoíris"},
    "colegio": {"bronce": "Trofeo tech de bronce", "plata": "Trofeo tech de plata", "oro": "Trofeo tech de oro"},
    "universidad": {"bronce": "Laurel de bronce", "plata": "Laurel dorado", "oro": "Diamante"},
}


def icono_medalla(fase, tipo=None):
    """Ruta del dibujo de la medalla. tipo=None -> la versión gris de 'todavía no la ganas'."""
    import os
    fase = fase if fase in NOMBRES_MEDALLA_FASE else "colegio"
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(raiz, "assets", "img", "medallas", f"{fase}_{tipo or 'bloqueada'}.png")


def nombre_medalla(fase, tipo):
    return NOMBRES_MEDALLA_FASE.get(fase, NOMBRES_MEDALLA_FASE["colegio"])[tipo]


# ---------------------------------------------------------------------------
# Funciones para recorrer el mapa
# ---------------------------------------------------------------------------
def carreras_de(fase):
    return FASES[fase]["carreras"]


def temas_de(fase, carrera):
    return FASES[fase]["carreras"][carrera]["temas"]


def niveles_de(fase, carrera, tema):
    return temas_de(fase, carrera)[tema]["niveles"]


def total_niveles(fase, carrera, tema):
    return len(niveles_de(fase, carrera, tema))


def existe_nivel(fase, carrera, tema, nivel):
    return nivel in (
        FASES.get(fase, {}).get("carreras", {}).get(carrera, {})
        .get("temas", {}).get(tema, {}).get("niveles", {})
    )


def con_semestres(fase, carrera):
    return bool(FASES[fase]["carreras"][carrera].get("con_semestres"))


def semestres_de(fase, carrera):
    return FASES[fase]["carreras"][carrera].get("semestres", {})


def temas_del_semestre(fase, carrera, semestre):
    return {k: v for k, v in temas_de(fase, carrera).items() if v.get("semestre") == semestre}


def medallas_posibles(fase, carrera):
    return sum(len(t["niveles"]) for t in temas_de(fase, carrera).values())


def minimo_aprobar(total):
    """Aciertos necesarios: el 60 % redondeado hacia arriba (3 de 5)."""
    return (total * 3 + 4) // 5


def aprobado(aciertos, total):
    return total > 0 and aciertos >= minimo_aprobar(total)


def tipo_medalla(nivel, total):
    """El último nivel da oro; el primero, bronce; los del medio, plata."""
    if nivel == total:
        return "oro"
    if nivel == 1:
        return "bronce"
    return "plata"
