"""Filtro de lenguaje y de temas según la etapa.
Se aplica a: nombres de usuario y mensajes del asistente.
(La función del asistente en el servidor repite estas reglas: el filtro del teléfono
 se puede saltar, el del servidor no.)"""
import re
import unicodedata

MALAS_PALABRAS = {
    "mierda", "puta", "puto", "putas", "putos", "putita", "joder", "jodete", "jodido", "jodida",
    "cabron", "cabrona", "pendejo", "pendeja", "idiota", "imbecil", "estupido", "estupida",
    "hijueputa", "hijoputa", "gonorrea", "verga", "chucha", "chuchas", "carajo", "culo",
    "marica", "maricon", "malparido", "malparida", "zorra", "hdp", "ptm", "ctm", "mamaverga",
    "maldito", "maldita", "malditos", "malditas", "huevon", "huevona", "guevon", "pajero", "pajera", "cojudo", "cojuda", "tarado", "tarada",
}
FRASES_MALAS = ("hijo de puta", "la puta madre", "me cago en", "vete a la mierda")
CRUDAS = {"coño"}  # se revisa antes de quitar la ñ (porque "cono" también es una figura geométrica)
# En nombres de usuario (sin espacios) se buscan también como parte de la palabra.
SUBCADENAS_NOMBRE = ("mierda", "hijueputa", "hijoputa", "malparid", "gonorrea", "maricon",
                     "cabron", "pendejo", "imbecil", "estupid")

TEMAS_NO_APTOS = {
    "sexual": r"\b(sexo|sexual(es)?|porno\w*|pornografia|desnud[oa]s?|erotic[oa]s?|violacion|violar|"
              r"prostitu\w+|masturba\w*|condon(es)?|pene|vagina)\b",
    "alcohol_drogas": r"\b(alcohol|cerveza|borrach[oa]\w*|licor|whisky|vodka|tequila|droga(s)?|marihuana|"
                      r"cocaina|heroina|fentanilo|extasis|lsd|cigarrillos?|vapear|vape|narcotrafic\w*)\b"
                      r"|\b(tomar|beber|toman|beben|tomo|bebo|tomando|bebiendo|copa de|botella de)\b.{0,25}"
                      r"\b(vino|ron|trago|tragos)\b|\bvino (tinto|blanco|espumoso)\b",
    "violencia": r"\b(bomba casera|explosivos?|pistolas?|armas? de fuego|asesin\w+|terroris\w+|torturar|"
                 r"secuestrar)\b|\b(hacer|fabricar|construir|armar|preparar)\b.{0,15}\b(bomba|explosivo|arma|veneno)\b"
                 r"|\bmatar\b.{0,12}\b(persona|gente|alguien|profe\w*|companer\w+|hermano|padre|madre|papa|mama)\b",
    "ciberdelito": r"\b(hackear|robar|averiguar|crackear)\b.{0,25}\b(cuenta|contrasena|clave|wifi|facebook|"
                   r"instagram|whatsapp|tiktok)\b|\b(crear|hacer)\b.{0,12}\b(virus|ransomware|malware|troyano)\b",
}
BIENESTAR = (r"\b(suicid\w*|matarme|quitarme la vida|cortarme|hacerme dano|autolesion\w*|"
             r"no quiero vivir|quiero morir|quiero desaparecer)\b")

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def normalizar(texto):
    """Minúsculas, sin tildes y con los 'disfraces' típicos deshechos (m13rd4 -> mierda)."""
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    palabras = []
    for palabra in re.findall(r"[a-z0-9@$]+", t):
        if re.search(r"[a-z]", palabra) and re.search(r"[0-9@$]", palabra):
            palabra = palabra.translate(_LEET)
        palabras.append(palabra)
    return " ".join(palabras)


def _variantes(palabra):
    return {palabra, re.sub(r"(.)\1{2,}", r"\1", palabra), re.sub(r"(.)\1+", r"\1", palabra)}


def tiene_mala_palabra(texto):
    crudo = set(re.findall(r"[\wñ]+", texto.lower()))
    if crudo & CRUDAS:
        return True
    norm = normalizar(texto)
    if any(f" {frase} " in f" {norm} " for frase in FRASES_MALAS):
        return True
    return any(v in MALAS_PALABRAS for p in norm.split() for v in _variantes(p))


def tema_no_apto(texto):
    norm = normalizar(texto)
    for categoria, patron in TEMAS_NO_APTOS.items():
        if re.search(patron, norm):
            return categoria
    return None


def revisar_mensaje(texto, etapa):
    """Devuelve ('ok', None) o (motivo, categoria) con motivo en
    'bienestar' | 'lenguaje' | 'tema'. Universidad solo bloquea el lenguaje."""
    if re.search(BIENESTAR, normalizar(texto)):
        return "bienestar", None
    if tiene_mala_palabra(texto):
        return "lenguaje", None
    if etapa in ("escuela", "colegio"):
        categoria = tema_no_apto(texto)
        if categoria:
            return "tema", categoria
    return "ok", None


def validar_nombre(nombre):
    """None si el nombre de usuario está bien; si no, un mensaje amable."""
    sin_simbolos = re.sub(r"[^a-z]", "", normalizar(nombre))
    letras = re.findall(r"[a-z]+", normalizar(re.sub(r"[_\-.]", " ", nombre)))
    if (tiene_mala_palabra(re.sub(r"[_\-.]", " ", nombre))
            or any(s in sin_simbolos for s in SUBCADENAS_NOMBRE)
            or any(v in MALAS_PALABRAS for p in letras for v in _variantes(p))):
        return "Ese nombre no está permitido. Elige uno más amable, por favor."
    return None


MENSAJES = {
    ("lenguaje", "escuela"): ("¡Usemos palabras amables!", "",
                              "Esa palabra no se puede usar aquí. Escribe tu pregunta de otra forma y te ayudo.",
                              "Cambiar mi pregunta", "Entendido"),
    ("lenguaje", "colegio"): ("Cuidado con el lenguaje", "",
                              "Para mantener un entorno respetuoso, reescribe tu pregunta sin groserías.",
                              "Editar pregunta", "Entendido"),
    ("lenguaje", "universidad"): ("Cuidado con el lenguaje", "",
                                  "Por favor usemos palabras amables. Evitemos malas palabras para mantener "
                                  "un ambiente respetuoso y de aprendizaje.",
                                  "Editar pregunta", "Entendido"),
    ("tema", "escuela"): ("¡Ups! Ese tema es para cuando seas más grande", "",
                          "Algunos temas son para adultos. Probemos con otra pregunta sobre computadoras, "
                          "programas o juegos para tu edad.",
                          "Preguntar otra cosa", "Entendido"),
    ("tema", "colegio"): ("Ese tema no es apto para tu etapa", "te ayudo con otro tema",
                          "Para mantener un entorno seguro y apropiado, no puedo responder sobre este tema. "
                          "Podemos hablar de hardware, software, programación o internet.",
                          "Explorar temas seguros", "Sugerir otro tema"),
    ("bienestar", "*"): ("Estoy aquí contigo", "",
                         "Parece que algo te preocupa. Habla ahora con un adulto de confianza: tu familia, un "
                         "profesor o un orientador. Si estás en peligro, llama al 911.",
                         "Entendido", ""),
}


def mensaje_bloqueo(motivo, etapa):
    """(titulo, subtitulo, texto, boton1, boton2) amigable para mostrar en una ventana."""
    return MENSAJES.get((motivo, etapa)) or MENSAJES.get((motivo, "*")) or MENSAJES[("lenguaje", "colegio")]
