from kivy.properties import StringProperty

from app import administracion, config
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo


class PantallaInicio(PantallaConFondo):
    aviso = StringProperty("")

    def on_pre_enter(self):
        if not config.configurado():
            self.aviso = "Firebase no está configurado todavía: por ahora solo puedes jugar como invitado."

    def jugar_como_invitado(self):
        """El invitado elige etapa, carrera y tema como cualquiera, pero no guarda nada."""
        en_hilo(administracion.registrar_visita_invitado)   # solo suma 1 al contador del día; no guarda datos
        self.manager.current = "fases"

    def ir_a_login(self):
        self.manager.current = "login"
