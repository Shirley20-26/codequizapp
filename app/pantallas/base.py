import os

from kivy.animation import Animation
from kivy.factory import Factory
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, ObjectProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget

from app import fuentes
from app.catalogo import ANIMACION_IMAGEN, ESTILOS
from app.colores import hex_a_rgba, texto_sobre

_M = ESTILOS["marca"]
_texturas = {}


def color_o_nada(codigo):
    """Color en formato Kivy; si el código está vacío, transparente (sin borde)."""
    return hex_a_rgba(codigo) if codigo else [0, 0, 0, 0]


def crear_textura(arriba, abajo):
    """Degradado vertical (arriba -> abajo): una textura de 2 píxeles que Kivy estira suavemente."""
    clave = (arriba, abajo)
    if clave not in _texturas:
        a = [int(round(v * 255)) for v in hex_a_rgba(arriba)[:3]]
        b = [int(round(v * 255)) for v in hex_a_rgba(abajo)[:3]]
        try:
            t = Texture.create(size=(1, 2), colorfmt="rgba")
            t.blit_buffer(bytes(b + [255] + a + [255]), colorfmt="rgba", bufferfmt="ubyte")  # fila 0 = abajo
            t.mag_filter = "linear"
            t.min_filter = "linear"
        except Exception:   # si el degradado fallara, se usa un color liso
            t = Texture.create(size=(1, 1), colorfmt="rgba")
            t.blit_buffer(bytes(a + [255]), colorfmt="rgba", bufferfmt="ubyte")
        _texturas[clave] = t
    return _texturas[clave]


class PantallaConFondo(Screen):
    """Pantalla base: todas heredan de aquí y comparten la paleta y las tipografías de su etapa.
    Por defecto usa la gama de la marca; aplicar_fase() la cambia a la de la etapa."""
    color_fondo = ListProperty(hex_a_rgba(_M["fondo"]))
    color_titulo = ListProperty(hex_a_rgba(_M["titulo"]))
    color_texto = ListProperty(hex_a_rgba(_M["texto"]))
    color_error = ListProperty(hex_a_rgba(_M["error"]))
    color_tarjeta = ListProperty(hex_a_rgba(_M["tarjeta"]))
    color_borde = ListProperty(color_o_nada(_M["borde"]))
    color_boton = ListProperty(hex_a_rgba(_M["boton"]))
    color_texto_boton = ListProperty(hex_a_rgba(_M["texto_boton"]))
    color_borde_boton = ListProperty(color_o_nada(_M["borde_boton"]))
    color_boton2 = ListProperty(hex_a_rgba(_M["boton2"]))
    color_texto_boton2 = ListProperty(hex_a_rgba(_M["texto_boton2"]))
    color_borde_boton2 = ListProperty(color_o_nada(_M["borde_boton2"]))
    color_barra = ListProperty(hex_a_rgba(_M["barra"]))
    color_barra_fondo = ListProperty(hex_a_rgba(_M["barra_fondo"]))
    textura_fondo = ObjectProperty(None)
    estilo_actual = _M
    fase_actual = "marca"      # etapa que está usando esta pantalla (la lee la bolita del asistente)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.aplicar_fase("marca")

    def aplicar_fase(self, fase):
        e = ESTILOS.get(fase, ESTILOS["marca"])
        self.estilo_actual = e
        self.fase_actual = fase if fase in ESTILOS else "marca"
        self.color_fondo = hex_a_rgba(e["fondo"])
        self.color_titulo = hex_a_rgba(e["titulo"])
        self.color_texto = hex_a_rgba(e["texto"])
        self.color_error = hex_a_rgba(e["error"])
        self.color_tarjeta = hex_a_rgba(e["tarjeta"])
        self.color_borde = color_o_nada(e["borde"])
        self.color_boton = hex_a_rgba(e["boton"])
        self.color_texto_boton = hex_a_rgba(e["texto_boton"])
        self.color_borde_boton = color_o_nada(e["borde_boton"])
        self.color_boton2 = hex_a_rgba(e["boton2"])
        self.color_texto_boton2 = hex_a_rgba(e["texto_boton2"])
        self.color_borde_boton2 = color_o_nada(e["borde_boton2"])
        self.color_barra = hex_a_rgba(e["barra"])
        self.color_barra_fondo = hex_a_rgba(e["barra_fondo"])
        self.textura_fondo = crear_textura(e["fondo"], e["fondo2"])
        self.aplicar_fuentes()

    def aplicar_fuentes(self):
        """Títulos y botones principales con la letra de título; el resto, con la letra de texto."""
        e = self.estilo_actual
        titulo, texto = fuentes.nombre(e["fuente_titulo"]), fuentes.nombre(e["fuente_texto"])
        corte = sp(22)
        for w in self.walk():
            if hasattr(w, "font_name") and hasattr(w, "font_size"):
                w.font_name = titulo if (w.font_size >= corte or getattr(w, "bold", False)) else texto


class BotonBase(ButtonBehavior, Label):
    """Botón en forma de píldora, con relleno y borde. Su dibujo está en estilos.kv."""
    background_color = ListProperty([1, 1, 1, 1])
    borde_color = ListProperty([0, 0, 0, 0])


class Tarjeta(BoxLayout):
    """Caja redondeada para agrupar contenido (como las tarjetas de las imágenes)."""
    fondo = ListProperty([1, 1, 1, 0.15])
    borde = ListProperty([0, 0, 0, 0])


class MedallaIcono(Widget):
    """Medalla: muestra el dibujo de su etapa (source); si no hay dibujo, un círculo de color. Diseño en estilos.kv."""
    source = StringProperty("")
    color = ListProperty([0.35, 0.35, 0.45, 1])
    borde = ListProperty([1, 1, 1, 1])


class Ojito(ButtonBehavior, Widget):
    """Ojito para mostrar/ocultar la contraseña. Su dibujo está en estilos.kv."""
    visible = BooleanProperty(False)     # True = la contraseña se ve


class CampoClave(BoxLayout):
    """Campo de contraseña con ojito. Se usa como un campo normal: campo.text"""
    hint_text = StringProperty("")

    @property
    def text(self):
        return self.ids.entrada.text

    @text.setter
    def text(self, valor):
        self.ids.entrada.text = valor


def crear_boton(estilo, indice, texto, altura, fuente=None, fondo=None, texto_color=None, borde=None):
    """Botón de las listas (etapas, carreras, temas, niveles) con la paleta de la etapa.
    Sin 'fondo': usa el color de opción (con su borde). Con 'fondo': ese color, sin borde salvo que se pida."""
    if fondo is None:
        color = estilo["opciones"][indice % len(estilo["opciones"])]
        letra = texto_color or estilo["texto_opcion"]
        marco = estilo["borde_opcion"] if borde is None else borde
    else:
        color = fondo
        letra = texto_color or texto_sobre(color)
        marco = borde or ""
    boton = Factory.BotonPrincipal()
    boton.height = dp(altura)
    boton.text = texto
    boton.background_color = hex_a_rgba(color)
    boton.color = hex_a_rgba(letra)
    boton.borde_color = color_o_nada(marco)
    boton.font_name = fuentes.nombre(estilo["fuente_titulo"])
    if fuente:
        boton.font_size = sp(fuente)
    return boton


class ImagenFlotante(FloatLayout):
    """Imagen que NUNCA está quieta: entra con un salto, y después flota y rebota sin parar.
    - Si el archivo es un GIF, Kivy lo reproduce solo (anim_delay) y además se mueve con Animation.
    - Si es PNG, el movimiento lo da Animation.
    La intensidad de cada etapa está en ANIMACION_IMAGEN (app/catalogo.py). Su dibujo está en estilos.kv."""
    source = StringProperty("")
    desfase = NumericProperty(0)     # cuánto está subida la imagen (la mueve Animation)
    escala = NumericProperty(1)      # entrada con "pop" y pequeño aplastado al rebotar
    fase = StringProperty("escuela")

    def configurar(self, fase):
        self.fase = fase if fase in ANIMACION_IMAGEN else "escuela"

    def on_source(self, *_):
        self.iniciar()

    def iniciar(self):
        """Arranca (o reinicia) la animación. Si no hay imagen no hace nada."""
        self.detener()
        if not self.source:
            return
        cfg = ANIMACION_IMAGEN[self.fase]
        alto, seg = dp(cfg["alto"]), cfg["seg"]
        self.escala = 0.55
        entrada = Animation(escala=1.0, d=0.55, t="out_elastic" if cfg["rebote"] else "out_quad")
        subir = Animation(desfase=alto, d=seg, t="out_quad")
        bajar = Animation(desfase=0, d=seg * 0.9, t="out_bounce" if cfg["rebote"] else "in_out_sine")
        ciclo = subir + bajar
        ciclo.repeat = True
        entrada.start(self)
        ciclo.start(self)
        if cfg["rebote"]:   # se aplasta un poquito cada vez que "cae"
            latido = Animation(escala=1.05, d=seg, t="in_out_sine") + Animation(escala=0.97, d=seg * 0.9, t="in_out_sine")
            latido.repeat = True
            entrada.bind(on_complete=lambda *_: latido.start(self))

    def detener(self):
        Animation.cancel_all(self)
        self.desfase = 0
        self.escala = 1


_CANDADO = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                       "assets", "img", "asistente", "candado.png")


class BolitaAsistente(ButtonBehavior, FloatLayout):
    """Bolita del asistente, abajo a la derecha. Flota suavemente sin parar.
    'bloqueada' = True (invitado): se ve el candado encima. Su dibujo está en estilos.kv."""
    icono = StringProperty("")
    candado = StringProperty(_CANDADO)
    bloqueada = BooleanProperty(False)
    desfase = NumericProperty(0)

    def iniciar(self):
        self.detener()
        ciclo = Animation(desfase=dp(5), d=1.1, t="in_out_sine") + Animation(desfase=0, d=1.1, t="in_out_sine")
        ciclo.repeat = True
        ciclo.start(self)

    def detener(self):
        Animation.cancel_all(self)
        self.desfase = 0


class Burbuja(Label):
    """Globo de chat. Todos del mismo ancho; el alto se ajusta al texto. Su dibujo está en estilos.kv."""
    fondo = ListProperty([1, 1, 1, 1])

    def __init__(self, texto, fondo, color, ancho, fuente, **kwargs):
        super().__init__(text=texto, color=color, font_name=fuente, size_hint=(None, None),
                         halign="left", valign="middle", **kwargs)
        self.fondo = fondo
        self.width = ancho
        self.text_size = (ancho - dp(28), None)
        self.height = dp(44)
        self.bind(texture_size=lambda _w, ts: setattr(self, "height", ts[1] + dp(22)))
