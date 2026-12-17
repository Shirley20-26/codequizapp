from kivy.properties import BooleanProperty

from app import auth
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo


class PantallaRecuperar(PantallaConFondo):
    ocupado = BooleanProperty(False)
    mensaje_ok = BooleanProperty(False)

    def on_pre_enter(self):
        self.ids.in_correo.text = ""
        self.ids.lbl_error.text = ""
        self.ocupado = False
        self.mensaje_ok = False

    def enviar(self):
        if self.ocupado:
            return
        correo = self.ids.in_correo.text
        self.ids.lbl_error.text = ""
        self.ocupado = True
        en_hilo(lambda: auth.recuperar_clave(correo), self._terminar)

    def _terminar(self, resultado, error):
        self.ocupado = False
        if error is not None:
            self.ids.lbl_error.text = "Ocurrió un problema inesperado. Inténtalo otra vez."
            return
        self.mensaje_ok, self.ids.lbl_error.text = resultado

    def volver(self):
        self.manager.current = "login"
