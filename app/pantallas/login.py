from kivy.properties import BooleanProperty

from app import auth
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo


class PantallaLogin(PantallaConFondo):
    ocupado = BooleanProperty(False)     # mientras se espera a Firebase el botón se desactiva

    def on_pre_enter(self):
        self.ids.in_correo.text = ""
        self.ids.in_clave.text = ""
        self.ids.lbl_error.text = ""
        self.ocupado = False

    def entrar(self):
        if self.ocupado:
            return
        correo, clave = self.ids.in_correo.text, self.ids.in_clave.text
        self.ids.in_clave.text = ""        # la contraseña no se queda en pantalla
        self.ids.lbl_error.text = ""
        self.ocupado = True
        # El trabajo con internet va en otro hilo: la pantalla no se congela ni se "bloquea".
        en_hilo(lambda: auth.iniciar_sesion(correo, clave), self._terminar)

    def _terminar(self, resultado, error):
        self.ocupado = False
        if error is not None:
            self.ids.lbl_error.text = "Ocurrió un problema inesperado. Inténtalo otra vez."
            return
        ok, mensaje = resultado
        if ok:
            self.manager.current = "menu"
        else:
            self.ids.lbl_error.text = mensaje

    def ir_a_recuperar(self):
        self.manager.current = "recuperar"

    def ir_a_registro(self):
        self.manager.current = "registro"

    def volver(self):
        self.manager.current = "inicio"
