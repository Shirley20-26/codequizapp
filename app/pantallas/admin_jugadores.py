from kivy.properties import StringProperty
from kivy.utils import escape_markup

from app import administracion
from app.catalogo import ESTILOS
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo, crear_boton

MAXIMO_EN_PANTALLA = 50
COLOR_BLOQUEADO = "#B45309"


class PantallaAdminJugadores(PantallaConFondo):
    """Lista de jugadores con buscador. Tocar uno abre su ficha."""
    estado = StringProperty("")
    _usuarios = []

    def on_pre_enter(self):
        self.aplicar_fase("colegio")
        self.estado = "Cargando jugadores..."
        en_hilo(administracion.listar_usuarios, self._listo)

    def _listo(self, r, error):
        if error:
            self.estado = administracion.mensaje_de_error(error)
            return
        self._usuarios = r
        self.filtrar()

    def filtrar(self):
        lista = administracion.buscar(self._usuarios, self.ids.buscador.text)
        caja = self.ids.contenedor
        caja.clear_widgets()
        estilo = ESTILOS["colegio"]
        for i, u in enumerate(lista[:MAXIMO_EN_PANTALLA]):
            marca = "  (BLOQUEADO)" if u["bloqueado"] else ""
            texto = (f"{escape_markup(str(u.get('nombre', '')))} · {u.get('etapa', '')}{marca}\n"
                     f"{u.get('puntos', 0)} puntos · {u.get('medallas', 0)} medallas")
            boton = crear_boton(estilo, i, texto, 64, fuente=estilo["tam_opcion"],
                                fondo=COLOR_BLOQUEADO if u["bloqueado"] else None)
            boton.bind(on_release=lambda _b, jugador=u: self.abrir(jugador))
            caja.add_widget(boton)
        extra = f" (se muestran {MAXIMO_EN_PANTALLA}: usa el buscador)" if len(lista) > MAXIMO_EN_PANTALLA else ""
        self.estado = f"{len(lista)} jugadores{extra}"

    def abrir(self, jugador):
        self.manager.get_screen("admin_jugador").abrir(jugador)
        self.manager.current = "admin_jugador"

    def volver(self):
        self.manager.current = "admin"
