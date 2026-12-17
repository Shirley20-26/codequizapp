from kivy.properties import StringProperty

from app import auth
from app.pantallas.base import PantallaConFondo


class PantallaAdmin(PantallaConFondo):
    """Menú del panel de administrador. Solo entra quien tiene su documento en 'admins' (si no, vuelve al menú)."""
    saludo = StringProperty("")

    def on_pre_enter(self):
        usuario = auth.usuario_actual()
        if not usuario or not usuario.get("es_admin"):
            self.manager.current = "menu"
            return
        self.aplicar_fase("colegio")
        self.saludo = f"Administrador: {usuario['usuario']}"

    def ir(self, pantalla):
        self.manager.current = pantalla

    def volver(self):
        self.manager.current = "menu"
