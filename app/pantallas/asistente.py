from kivy.clock import Clock
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget

from app import asistente, auth, filtros, fuentes, ventanas
from app.colores import hex_a_rgba
from app.hilos import en_hilo
from app.pantallas.base import Burbuja, PantallaConFondo

SALUDOS = {
    "escuela": "¡Hola! Soy tu ayudante. ¿Qué duda tienes?",
    "colegio": "¡Hola! Soy tu tutor de COLEGIO. Puedo ayudarte con tus dudas de estudio. ¿Qué tema quieres repasar hoy?",
    "universidad": "Bienvenido. Haz tu pregunta académica: matemáticas, historia, ciencia, idiomas y más.",
}
TITULOS = {"escuela": "Haz tu pregunta", "colegio": "Tutor COLEGIO", "universidad": "Preguntas libres"}


class PantallaAsistente(PantallaConFondo):
    """Chat con el asistente. Solo se abre con cuenta (el invitado ve el candado en la bolita)."""
    titulo = StringProperty("Asistente")
    estado = StringProperty("")
    fase = "colegio"
    volver_a = "menu"
    contexto = {}
    ocupado = False
    _usuario = None

    def abrir(self, volver_a, contexto=None):
        self.volver_a = volver_a
        self.contexto = contexto or {}

    def on_pre_enter(self):
        usuario = auth.usuario_actual()
        if usuario is None:        # seguridad extra: un invitado nunca llega aquí
            return
        self.fase = usuario["fase"]
        self.aplicar_fase(self.fase)
        self.titulo = TITULOS[self.fase]
        self.estado = "Escribe tu duda y toca Enviar."
        if self._usuario != usuario["id"]:     # otra persona (o primera vez): conversación nueva
            self._usuario = usuario["id"]
            self.ids.lista.clear_widgets()
            self._agregar(SALUDOS[self.fase], mio=False)

    def limitar(self):
        entrada = self.ids.entrada
        if len(entrada.text) > asistente.LIMITE:
            entrada.text = entrada.text[:asistente.LIMITE]

    def _agregar(self, texto, mio):
        e = self.estilo_actual
        ancho = max(self.width * 0.78, 200)
        fondo = hex_a_rgba(e["boton"] if mio else e["tarjeta"])
        letra = hex_a_rgba(e["texto_boton"] if mio else e["texto"])
        globo = Burbuja(texto, fondo, letra, ancho, fuentes.nombre(e["fuente_texto"]))
        fila = BoxLayout(size_hint_y=None, height=globo.height)
        if mio:
            fila.add_widget(Widget())
            fila.add_widget(globo)
        else:
            fila.add_widget(globo)
            fila.add_widget(Widget())
        globo.bind(height=lambda _w, h: setattr(fila, "height", h))
        self.ids.lista.add_widget(fila)
        self._bajar()
        return globo

    def _bajar(self):
        Clock.schedule_once(lambda _dt: setattr(self.ids.scroll, "scroll_y", 0), 0.05)

    def _editar(self, limpiar):
        if limpiar:
            self.ids.entrada.text = ""
        self.ids.entrada.focus = True

    def enviar(self):
        if self.ocupado:
            return
        texto = self.ids.entrada.text.strip()
        if not texto:
            return
        motivo, _categoria = filtros.revisar_mensaje(texto, self.fase)   # aviso inmediato, sin esperar internet
        if motivo != "ok":
            ventanas.mostrar_bloqueo(self.fase, motivo, self._editar)
            return
        self.ids.entrada.text = ""
        self._agregar(texto, mio=True)
        pensando = self._agregar("Pensando...", mio=False)
        self.ocupado = True
        fase, contexto = self.fase, self.contexto
        en_hilo(lambda: asistente.preguntar(texto, fase, contexto),
                lambda r, error: self._respuesta(pensando, r, error))

    def _respuesta(self, pensando, resultado, error):
        self.ocupado = False
        if error or not resultado:
            pensando.text = "Ups, no pude responder ahora. Intenta de nuevo en un momento."
        elif resultado["estado"] == "bloqueado":
            self.ids.lista.remove_widget(pensando.parent)
            ventanas.mostrar_bloqueo(self.fase, resultado["motivo"], self._editar)
        else:
            pensando.text = resultado.get("respuesta") or "No encontré una respuesta. Prueba con otras palabras."
        self._bajar()

    def volver(self):
        self.manager.current = self.volver_a
