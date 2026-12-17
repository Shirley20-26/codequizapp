from kivy.properties import StringProperty

from app import administracion
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo

NOMBRES = {"escuela": "Escuela", "colegio": "Colegio", "universidad": "Universidad"}


class PantallaAdminResumen(PantallaConFondo):
    """Estadísticas: jugadores por etapa, bloqueados, puntos y entradas como invitado."""
    texto = StringProperty("")

    def on_pre_enter(self):
        self.aplicar_fase("colegio")
        self.actualizar()

    def actualizar(self):
        self.texto = "Cargando..."
        en_hilo(administracion.estadisticas, self._listo)

    def _listo(self, r, error):
        if error:
            self.texto = administracion.mensaje_de_error(error)
            return
        etapas = "\n".join(f"   {NOMBRES.get(k, k)}: {v}" for k, v in sorted(r["por_etapa"].items(), key=lambda x: str(x[0])))
        self.texto = (
            f"[b]Jugadores registrados:[/b] {r['jugadores']}\n{etapas}\n\n"
            f"[b]Cuentas bloqueadas:[/b] {r['bloqueados']}\n"
            f"[b]Puntos acumulados:[/b] {r['puntos']}\n"
            f"[b]Medallas ganadas:[/b] {r['medallas']}\n\n"
            f"[b]Entradas como invitado[/b]\n"
            f"   Hoy: {r['invitados_hoy']}\n   Últimos 7 días: {r['invitados_7_dias']}\n   Total: {r['invitados_total']}")

    def volver(self):
        self.manager.current = "admin"
