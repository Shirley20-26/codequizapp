import os

from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput

from app import filtros, fuentes
from app.catalogo import ESTILOS
from app.colores import hex_a_rgba

_IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "img")


def _etiqueta(texto, tamano, **extra):
    lbl = Label(text=texto, font_size=tamano, halign="center", valign="middle",
                markup=True, **extra)
    lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
    return lbl


def mostrar_codigo(titulo, mensaje, codigo, al_cerrar):
    """Ventana emergente que muestra el código de recuperación (celeste, sin amarillo)."""
    contenido = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
    contenido.add_widget(_etiqueta(mensaje, "15sp"))
    contenido.add_widget(_etiqueta(f"[b]{codigo}[/b]", "28sp", color=(0.22, 0.74, 0.97, 1)))

    boton = Button(text="Ya lo guardé", size_hint_y=None, height=dp(50),
                   background_normal="", background_color=(0.55, 0.36, 0.96, 1),
                   color=(1, 1, 1, 1))
    contenido.add_widget(boton)

    ventana = Popup(title=titulo, content=contenido, size_hint=(0.92, 0.6),
                    auto_dismiss=False)  # no se cierra tocando afuera

    def cerrar(*_):
        ventana.dismiss()
        al_cerrar()

    boton.bind(on_release=cerrar)
    ventana.open()


# ---------------------------------------------------------------------------
# Ventanas amables del asistente (Fase 4): usan los colores y letras de la etapa
# ---------------------------------------------------------------------------
def icono_asistente(fase):
    """Ruta del icono redondo de la bolita para esa etapa (si no hay etapa, el de Colegio)."""
    nombre = fase if fase in ("escuela", "colegio", "universidad") else "colegio"
    return os.path.join(_IMG, "asistente", nombre + ".png")


def _parrafo(texto, tam, color, fuente, negrita=False):
    lbl = Label(text=texto, font_size=sp(tam), color=hex_a_rgba(color), bold=negrita, font_name=fuente,
                halign="center", valign="top", size_hint_y=None, markup=False)
    lbl.bind(width=lambda l, w: setattr(l, "text_size", (w, None)))
    lbl.bind(texture_size=lambda l, ts: setattr(l, "height", ts[1] + dp(4)))
    return lbl


def _modal(estilo, hijos):
    """Tarjeta redondeada centrada sobre fondo oscurecido. 'hijos' son los widgets de dentro (de arriba a abajo)."""
    ventana = ModalView(size_hint=(0.9, None), auto_dismiss=False, background="", background_color=(0, 0, 0, 0),
                        overlay_color=(0, 0, 0, 0.55))
    caja = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10))
    with caja.canvas.before:
        Color(*hex_a_rgba(estilo["tarjeta"]))
        fondo = RoundedRectangle(pos=caja.pos, size=caja.size, radius=[dp(26)])
        Color(*hex_a_rgba(estilo["borde"] or estilo["tarjeta"]))
        borde = Line(rounded_rectangle=(caja.x, caja.y, caja.width, caja.height, dp(26)), width=dp(1.5))

    def pintar(*_):
        fondo.pos, fondo.size = caja.pos, caja.size
        borde.rounded_rectangle = (caja.x, caja.y, caja.width, caja.height, dp(26))

    caja.bind(pos=pintar, size=pintar)
    caja.bind(minimum_height=lambda c, h: setattr(ventana, "height", h))
    for h in hijos:
        caja.add_widget(h)
    ventana.add_widget(caja)
    return ventana, caja


def _botones(fase, izquierda, derecha, al_izq, al_der, ventana):
    """Una o dos píldoras abajo: la de la izquierda es secundaria; la de la derecha, principal."""
    from app.pantallas.base import crear_boton
    e = ESTILOS.get(fase, ESTILOS["marca"])
    fila = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))

    def pulsar(accion):
        def f(*_):
            ventana.dismiss()
            if accion:
                accion()
        return f

    if izquierda:
        b = crear_boton(e, 0, izquierda, 50, fuente=14, fondo=e["boton2"], texto_color=e["texto_boton2"],
                        borde=e["borde_boton2"])
        b.bind(on_release=pulsar(al_izq))
        fila.add_widget(b)
    if derecha:
        b = crear_boton(e, 0, derecha, 50, fuente=14, fondo=e["boton"], texto_color=e["texto_boton"],
                        borde=e["borde_boton"])
        b.bind(on_release=pulsar(al_der))
        fila.add_widget(b)
    return fila


def mostrar_bloqueo(fase, motivo, al_editar=None):
    """Mensaje amable cuando la pregunta no está permitida (lenguaje, tema no apto o bienestar).
    al_editar(limpiar): se llama si la persona elige corregir su pregunta (limpiar=True si el tema no es apto)."""
    e = ESTILOS.get(fase, ESTILOS["marca"])
    titulo, sub, texto, boton1, boton2 = filtros.mensaje_bloqueo(motivo, fase)
    letra_t, letra_x = fuentes.nombre(e["fuente_titulo"]), fuentes.nombre(e["fuente_texto"])
    icono = Image(source=icono_asistente(fase), size_hint_y=None, height=dp(72))
    hijos = [icono, _parrafo(titulo, 21, e["titulo"], letra_t, True)]
    if sub:
        hijos.append(_parrafo(sub, 15, e["texto"], letra_x))
    hijos.append(_parrafo(texto, 15, e["texto"], letra_x))
    ventana, caja = _modal(e, hijos)
    limpiar = motivo == "tema"
    if boton2:      # dos botones: corregir la pregunta / entendido
        fila = _botones(fase, boton1, boton2, lambda: al_editar and al_editar(limpiar), None, ventana)
    else:           # un solo botón (mensaje de bienestar)
        fila = _botones(fase, None, boton1, None, None, ventana)
    caja.add_widget(fila)
    ventana.open()
    return ventana


def mostrar_invitado_bloqueado(fase, al_crear_cuenta=None):
    """Asistente bloqueado para el invitado: candado + mensaje + 'Más tarde' / 'Crear cuenta'."""
    e = ESTILOS.get(fase, ESTILOS["marca"])
    letra_t, letra_x = fuentes.nombre(e["fuente_titulo"]), fuentes.nombre(e["fuente_texto"])
    candado = Image(source=os.path.join(_IMG, "asistente", "candado.png"), size_hint_y=None, height=dp(72))
    hijos = [
        candado,
        _parrafo("Asistente disponible al registrarte", 20, e["titulo"], letra_t, True),
        _parrafo("Cuando te registres tendrás acceso a este asistente", 16, e["texto"], letra_x),
        _parrafo("Respuestas personalizadas  ·  Ayuda 24/7  ·  Sugerencias para ti", 12, e["texto"], letra_x),
    ]
    ventana, caja = _modal(e, hijos)
    from app.pantallas.base import crear_boton
    fila = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
    mas_tarde = crear_boton(e, 0, "Más tarde", 50, fuente=14, fondo=e["boton2"], texto_color=e["texto_boton2"],
                            borde=e["borde_boton2"])
    crear = crear_boton(e, 0, "Crear cuenta", 50, fuente=14, fondo=e["boton"], texto_color=e["texto_boton"],
                        borde=e["borde_boton"])
    mas_tarde.bind(on_release=lambda *_: ventana.dismiss())

    def ir(*_):
        ventana.dismiss()
        if al_crear_cuenta:
            al_crear_cuenta()

    crear.bind(on_release=ir)
    fila.add_widget(mas_tarde)
    fila.add_widget(crear)
    caja.add_widget(fila)
    ventana.open()
    return ventana


def mostrar_confirmacion(fase, titulo, texto, boton_si, al_si, boton_no="Cancelar"):
    """¿Seguro? Dos botones: cancelar y confirmar (por ejemplo, para eliminar una pregunta)."""
    e = ESTILOS.get(fase, ESTILOS["marca"])
    letra_t, letra_x = fuentes.nombre(e["fuente_titulo"]), fuentes.nombre(e["fuente_texto"])
    ventana, caja = _modal(e, [_parrafo(titulo, 20, e["titulo"], letra_t, True), _parrafo(texto, 15, e["texto"], letra_x)])
    caja.add_widget(_botones(fase, boton_no, boton_si, None, al_si, ventana))
    ventana.open()
    return ventana


def pedir_texto(fase, titulo, texto, boton_ok, al_aceptar, maximo=120):
    """Ventana con un campo para escribir (por ejemplo, el motivo de un bloqueo). Llama al_aceptar(texto)."""
    e = ESTILOS.get(fase, ESTILOS["marca"])
    letra_t, letra_x = fuentes.nombre(e["fuente_titulo"]), fuentes.nombre(e["fuente_texto"])
    campo = TextInput(multiline=False, size_hint_y=None, height=dp(46), font_size=sp(16), hint_text="Escribe aquí",
                      write_tab=False)
    ventana, caja = _modal(e, [_parrafo(titulo, 20, e["titulo"], letra_t, True), _parrafo(texto, 15, e["texto"], letra_x),
                               campo])
    caja.add_widget(_botones(fase, "Cancelar", boton_ok, None, lambda: al_aceptar(campo.text.strip()[:maximo]), ventana))
    ventana.open()
    return ventana
