from kivy.properties import BooleanProperty

from app import auth
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo

CAMPOS = ("in_usuario", "in_correo", "in_dia", "in_mes", "in_anio", "in_clave", "in_clave2")


class PantallaRegistro(PantallaConFondo):
    ocupado = BooleanProperty(False)
    ya_tiene_cuenta = BooleanProperty(False)    # muestra el botón "Ir a iniciar sesión"

    def on_pre_enter(self):
        self.limpiar()

    def limpiar(self):
        for campo in CAMPOS:
            self.ids[campo].text = ""
        self.ids.lbl_error.text = ""
        self.ocupado = False
        self.ya_tiene_cuenta = False

    def crear_cuenta(self):
        if self.ocupado:
            return
        datos = [self.ids[c].text for c in CAMPOS]
        self.ids.in_clave.text = ""
        self.ids.in_clave2.text = ""
        self.ids.lbl_error.text = ""
        self.ya_tiene_cuenta = False
        self.ocupado = True
        usuario, correo, dia, mes, anio, clave, clave2 = datos
        en_hilo(lambda: auth.registrar(usuario, correo, dia, mes, anio, clave, clave2), self._terminar)

    def _terminar(self, resultado, error):
        self.ocupado = False
        if error is not None:
            self.ids.lbl_error.text = "Ocurrió un problema inesperado. Inténtalo otra vez."
            return
        ok, mensaje = resultado
        if ok:
            self.limpiar()
            self.manager.current = "menu"
            return
        self.ids.lbl_error.text = mensaje
        self.ya_tiene_cuenta = mensaje.startswith("Ya tienes cuenta")

    def ir_a_login(self):
        self.manager.current = "login"

    def volver(self):
        self.manager.current = "inicio"
