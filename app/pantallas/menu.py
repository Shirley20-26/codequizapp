from kivy.properties import BooleanProperty, StringProperty

from app import auth, progreso
from app.catalogo import FASES
from app.pantallas.base import PantallaConFondo


class PantallaMenu(PantallaConFondo):
    saludo = StringProperty("")
    etapa = StringProperty("")
    resumen = StringProperty("")
    aviso = StringProperty("")
    etapa_titulo = StringProperty("")
    es_admin = BooleanProperty(False)

    def on_pre_enter(self):
        usuario = auth.usuario_actual()
        if usuario is None:
            return
        self.aplicar_fase(usuario["fase"])
        self.es_admin = bool(usuario.get("es_admin"))
        self.saludo = f"¡Hola, {usuario['usuario']}!"
        self.etapa_titulo = FASES[usuario["fase"]]["nombre"].upper()
        self.etapa = f"Etapa: {FASES[usuario['fase']]['nombre']}"
        self.resumen = (f"Puntos: {progreso.puntos_totales()}   "
                        f"Medallas: {progreso.total_medallas()}")
        self.aviso = ("Tienes partidas sin enviar: se enviarán cuando haya internet."
                      if progreso.hay_pendientes() else "")

    def jugar(self):
        fases = progreso.fases_disponibles()
        if len(fases) == 1:
            # Un registrado juega la etapa que le toca por su edad: se salta la pantalla de etapas
            self.manager.get_screen("fases").elegir(fases[0])
        else:
            self.manager.current = "fases"

    def abrir_admin(self):
        self.manager.current = "admin"

    def cerrar_sesion(self):
        auth.cerrar_sesion()
        self.manager.current = "inicio"
