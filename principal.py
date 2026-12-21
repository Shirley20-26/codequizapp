"""Programa principal de CodeQuiz. Lo arranca main.py."""
import os
import traceback

from kivy.app import App
from kivy.base import ExceptionHandler, ExceptionManager
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.screenmanager import FadeTransition, ScreenManager
from kivy.utils import platform

import diagnostico
from app import auth, config, fuentes, preguntas, progreso, ventanas
from app.hilos import en_hilo
from app.pantallas.admin import PantallaAdmin
from app.pantallas.admin_editar import PantallaAdminEditar
from app.pantallas.admin_jugador import PantallaAdminJugador
from app.pantallas.admin_jugadores import PantallaAdminJugadores
from app.pantallas.admin_preguntas import PantallaAdminPreguntas
from app.pantallas.admin_resumen import PantallaAdminResumen
from app.pantallas.asistente import PantallaAsistente
from app.pantallas.base import BolitaAsistente
from app.pantallas.carreras import PantallaCarreras
from app.pantallas.fases import PantallaFases
from app.pantallas.inicio import PantallaInicio
from app.pantallas.login import PantallaLogin
from app.pantallas.menu import PantallaMenu
from app.pantallas.niveles import PantallaNiveles
from app.pantallas.quiz import PantallaQuiz
from app.pantallas.recuperar import PantallaRecuperar
from app.pantallas.registro import PantallaRegistro
from app.pantallas.resultado import PantallaResultado
from app.pantallas.semestres import PantallaSemestres
from app.pantallas.temas import PantallaTemas

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Tamaño de la ventana en la PC (ancho, alto). Si la quieres más chica o grande, cambia estos dos números.
VENTANA_PC = (320, 580)

# Solo en la PC: simula el tamaño de un celular para probar.
if platform not in ("android", "ios"):
    Window.size = VENTANA_PC
else:
    try:
        Window.softinput_mode = "below_target"   # el teclado sube el campo de escribir, no tapa el chat
    except Exception:   # noqa: BLE001  (no es esencial: si falla, la app sigue)
        traceback.print_exc()

# Pantallas donde se ve la bolita del asistente (no en inicio, login, registro ni en el propio chat)
PANTALLAS_CON_BOLITA = ("menu", "fases", "carreras", "semestres", "temas", "niveles", "quiz", "resultado")

ARCHIVOS_KV = (
    "estilos", "inicio", "login", "registro", "recuperar", "menu",
    "fases", "carreras", "semestres", "temas", "niveles", "quiz", "resultado", "asistente",
    "admin", "admin_resumen", "admin_jugadores", "admin_jugador", "admin_preguntas", "admin_editar",
)


class ManejadorErrores(ExceptionHandler):
    """Si un botón falla, la app NO se cierra: el error se muestra en la terminal
    y se guarda en errores.log (así podemos ver qué pasó)."""
    ruta_log = None

    def handle_exception(self, inst):
        texto = "".join(traceback.format_exception(type(inst), inst, inst.__traceback__))
        print("\n===== ERROR EN LA APP =====\n" + texto)
        if ManejadorErrores.ruta_log:
            try:
                with open(ManejadorErrores.ruta_log, "a", encoding="utf-8") as archivo:
                    archivo.write(texto + "\n")
            except OSError:
                pass
        return ExceptionManager.PASS


ExceptionManager.add_handler(ManejadorErrores())


class CodeQuizApp(App):
    title = "CodeQuiz"

    def build(self):
        # 1. Carpeta privada de la app: aquí solo queda el token de sesión y los puntajes pendientes
        auth.iniciar(self.user_data_dir)
        progreso.iniciar(self.user_data_dir)
        ManejadorErrores.ruta_log = os.path.join(self.user_data_dir, "errores.log")
        print("Firebase configurado:", config.configurado())

        try:
            print("Tipografías cargadas:", fuentes.registrar())
        except Exception:   # noqa: BLE001  (sin tipografías especiales se usa la letra por defecto)
            traceback.print_exc()

        # 2. Diseños
        for archivo in ARCHIVOS_KV:
            Builder.load_file(os.path.join(BASE_DIR, "kv", f"{archivo}.kv"))

        # 3. Pantallas
        gestor = ScreenManager(transition=FadeTransition(duration=0.2))
        for pantalla in (
            PantallaInicio(name="inicio"), PantallaLogin(name="login"),
            PantallaRegistro(name="registro"), PantallaRecuperar(name="recuperar"),
            PantallaMenu(name="menu"), PantallaFases(name="fases"),
            PantallaCarreras(name="carreras"), PantallaSemestres(name="semestres"), PantallaTemas(name="temas"),
            PantallaNiveles(name="niveles"), PantallaQuiz(name="quiz"),
            PantallaResultado(name="resultado"), PantallaAsistente(name="asistente"),
            PantallaAdmin(name="admin"), PantallaAdminResumen(name="admin_resumen"),
            PantallaAdminJugadores(name="admin_jugadores"), PantallaAdminJugador(name="admin_jugador"),
            PantallaAdminPreguntas(name="admin_preguntas"), PantallaAdminEditar(name="admin_editar"),
        ):
            gestor.add_widget(pantalla)

        # 4. Si ya había una sesión guardada, se intenta abrir en segundo plano
        #    (la app no se queda esperando: se puede jugar de invitado mientras tanto)
        if config.configurado():
            try:
                preguntas.cargar_cambios()  # cambios del administrador sobre las preguntas (pocas lecturas)
            except Exception:   # noqa: BLE001
                traceback.print_exc()
            en_hilo(auth.restaurar_sesion, lambda r, e: self._sesion_lista(gestor, r))

        # 5. Bolita del asistente encima de todas las pantallas (abajo a la derecha)
        raiz = FloatLayout()
        raiz.add_widget(gestor)
        self.bolita = BolitaAsistente(size_hint=(None, None), size=(dp(58), dp(58)),
                                      pos_hint={"right": 0.97, "y": 0.015})
        self.bolita.bind(on_release=lambda *_: self.tocar_bolita(gestor))
        raiz.add_widget(self.bolita)
        gestor.bind(current=lambda *_: Clock.schedule_once(lambda _dt: self.actualizar_bolita(gestor), 0.1))
        Clock.schedule_once(lambda _dt: self.actualizar_bolita(gestor), 0.2)
        Clock.schedule_once(lambda _dt: diagnostico.arranque_ok(), 4)   # ya se ve y funciona: se borra la marca de arranque
        return raiz

    def on_pause(self):
        """En Android, si esto no devuelve True, la app se CIERRA cada vez que se pausa."""
        return True

    def on_resume(self):
        pass

    def actualizar_bolita(self, gestor):
        """Muestra u oculta la bolita según la pantalla; pone el icono de la etapa y el candado si es invitado."""
        visible = gestor.current in PANTALLAS_CON_BOLITA
        self.bolita.opacity = 1 if visible else 0
        self.bolita.disabled = not visible
        if not visible:
            self.bolita.detener()
            return
        usuario = auth.usuario_actual()
        fase = usuario["fase"] if usuario else getattr(gestor.current_screen, "fase_actual", "marca")
        self.bolita.icono = ventanas.icono_asistente(fase)
        self.bolita.bloqueada = usuario is None
        self.bolita.iniciar()

    def tocar_bolita(self, gestor):
        usuario = auth.usuario_actual()
        if usuario is None:   # invitado: candado y mensaje amable
            fase = getattr(gestor.current_screen, "fase_actual", "marca")
            ventanas.mostrar_invitado_bloqueado(fase, lambda: setattr(gestor, "current", "registro"))
            return
        contexto = {}
        if gestor.current == "quiz":     # el asistente sabe en qué pregunta estás (y si ya la respondiste)
            quiz = gestor.get_screen("quiz")
            pregunta = quiz.preguntas[quiz.indice]
            contexto = {"materia": pregunta.get("materia", ""), "pregunta": pregunta["pregunta"],
                        "respondida": bool(quiz.bloqueado)}
        chat = gestor.get_screen("asistente")
        chat.abrir(gestor.current, contexto)
        gestor.current = "asistente"

    def _sesion_lista(self, gestor, resultado):
        if not resultado:
            return
        abierta, motivo = resultado
        if abierta and gestor.current == "inicio":
            gestor.current = "menu"
        elif motivo == "sin_conexion":
            gestor.get_screen("inicio").aviso = ("Sin internet: no pude abrir tu sesión. "
                                                 "Puedes jugar de invitado o iniciar sesión cuando haya conexión.")

