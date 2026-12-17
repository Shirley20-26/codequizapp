from kivy.properties import StringProperty
from kivy.utils import escape_markup

from app import administracion, ventanas
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo


class PantallaAdminJugador(PantallaConFondo):
    """Ficha de un jugador: datos, avance, bloquear/desbloquear y enviar correo para cambiar la contraseña."""
    info = StringProperty("")
    avance = StringProperty("")
    estado = StringProperty("")
    texto_bloqueo = StringProperty("Bloquear jugador")
    usuario = None

    def abrir(self, usuario):
        self.usuario = usuario

    def on_pre_enter(self):
        self.aplicar_fase("colegio")
        self.estado = ""
        self._pintar_datos()
        self.avance = "Cargando avance..."
        uid = self.usuario["uid"]
        en_hilo(lambda: administracion.progreso_de(uid), self._avance)

    def _pintar_datos(self):
        u = self.usuario
        e = escape_markup
        motivo = f" — {e(u.get('motivo_bloqueo', ''))}" if u["bloqueado"] and u.get("motivo_bloqueo") else ""
        self.info = (f"[b]{e(str(u.get('nombre', '')))}[/b]\n{e(str(u.get('correo', '')))}\n"
                     f"Etapa: {u.get('etapa', '')}\nPuntos: {u.get('puntos', 0)} · Medallas: {u.get('medallas', 0)}\n"
                     f"Estado: {'BLOQUEADO' + motivo if u['bloqueado'] else 'Activo'}")
        self.texto_bloqueo = "Desbloquear jugador" if u["bloqueado"] else "Bloquear jugador"

    def _avance(self, r, error):
        if error:
            self.avance = administracion.mensaje_de_error(error)
            return
        if not r["niveles_jugados"]:
            self.avance = "Todavía no ha jugado ningún nivel."
            return
        lineas = [f"[b]Niveles jugados:[/b] {r['niveles_jugados']}   [b]Superados:[/b] {r['niveles_superados']}",
                  f"[b]Intentos:[/b] {r['intentos']}   [b]Puntos:[/b] {r['puntos']}", ""]
        for t in r["temas"][:30]:
            lineas.append(f"• {escape_markup(str(t['nombre']))}: {t['superados']} de {t['total']} niveles "
                          f"({t['puntos']} pts, {t['intentos']} intentos)")
        self.avance = "\n".join(lineas)

    # ---- bloquear / desbloquear
    def alternar_bloqueo(self):
        u = self.usuario
        if u["bloqueado"]:
            ventanas.mostrar_confirmacion("colegio", "Desbloquear", f"¿Desbloquear a {u.get('nombre', '')}?",
                                          "Desbloquear", lambda: self._bloquear(False, ""))
        else:
            ventanas.pedir_texto("colegio", "Bloquear jugador", "Escribe el motivo (lo verá el jugador).", "Bloquear",
                                 lambda motivo: self._bloquear(True, motivo))

    def _bloquear(self, bloquear, motivo):
        self.estado = "Guardando..."
        uid = self.usuario["uid"]
        en_hilo(lambda: administracion.bloquear_usuario(uid, bloquear, motivo),
                lambda r, error: self._bloqueado(error, bloquear, motivo))

    def _bloqueado(self, error, bloquear, motivo):
        if error:
            self.estado = administracion.mensaje_de_error(error)
            return
        self.usuario["bloqueado"] = bloquear
        self.usuario["motivo_bloqueo"] = motivo if bloquear else ""
        self._pintar_datos()
        self.estado = "Jugador bloqueado." if bloquear else "Jugador desbloqueado."

    # ---- contraseña
    def restablecer(self):
        correo = self.usuario.get("correo", "")
        ventanas.mostrar_confirmacion("colegio", "Cambiar contraseña", f"Se enviará un correo a {correo} para que elija una nueva.",
                                      "Enviar correo", lambda: self._enviar(correo))

    def _enviar(self, correo):
        self.estado = "Enviando..."
        en_hilo(lambda: administracion.enviar_restablecer(correo),
                lambda r, error: setattr(self, "estado", administracion.mensaje_de_error(error) if error
                                         else "Correo enviado."))

    def volver(self):
        self.manager.current = "admin_jugadores"
