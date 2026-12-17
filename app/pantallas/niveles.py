from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout

from app import auth, progreso
from app.catalogo import COLORES_MEDALLA, ESTILOS, icono_medalla, temas_de, tipo_medalla
from app.colores import hex_a_rgba
from app.pantallas.base import MedallaIcono, PantallaConFondo, crear_boton

COLOR_BLOQUEADO = "#64748B"      # gris
SIN_MEDALLA = [0.35, 0.35, 0.45, 1]


class PantallaNiveles(PantallaConFondo):
    """Lista de niveles de un tema, con su medalla y bloqueo."""
    titulo = StringProperty("")
    subtitulo = StringProperty("")
    fase = "escuela"
    carrera = "general"
    tema = "hardware_software"

    def abrir(self, fase, carrera, tema):
        self.fase, self.carrera, self.tema = fase, carrera, tema

    def on_pre_enter(self):
        self.aplicar_fase(self.fase)
        estilo = ESTILOS[self.fase]
        info = temas_de(self.fase, self.carrera)[self.tema]
        self.titulo = info["nombre"]
        self.subtitulo = "Elige tu nivel"
        invitado = auth.usuario_actual() is None
        total = len(info["niveles"])

        caja = self.ids.contenedor
        caja.clear_widgets()
        for nivel, nombre in info["niveles"].items():
            estado = progreso.estado_nivel(self.fase, self.carrera, self.tema, nivel)
            abierto = progreso.nivel_desbloqueado(self.fase, self.carrera, self.tema, nivel)

            icono = MedallaIcono()
            icono.pos_hint = {"center_y": 0.5}
            icono.borde = hex_a_rgba(estilo["titulo"])
            tipo = tipo_medalla(nivel, total)
            icono.color = list(COLORES_MEDALLA[tipo]) if estado["superado"] else list(SIN_MEDALLA)
            icono.source = icono_medalla(self.fase, tipo if estado["superado"] else None)   # dibujo de la etapa

            if abierto and estado["superado"]:
                detalle = f"Mejor puntaje: {estado['mejor_puntaje']}"
            elif abierto:
                detalle = "¡A jugar!"
            elif invitado:
                detalle = "Regístrate para desbloquear"
            else:
                detalle = "Bloqueado: supera el nivel anterior"

            boton = crear_boton(
                estilo, nivel - 1, f"Nivel {nivel}: {nombre}\n{detalle}",
                estilo["alto_fila"], fuente=estilo["tam_opcion"],
                fondo=None if abierto else COLOR_BLOQUEADO,
            )
            boton.size_hint_y = 1   # llena la fila
            boton.disabled = not abierto
            boton.bind(on_release=lambda _b, n=nivel: self.jugar_nivel(n))

            fila = BoxLayout(size_hint_y=None, height=dp(estilo["alto_fila"]), spacing=dp(10))
            fila.add_widget(icono)
            fila.add_widget(boton)
            caja.add_widget(fila)

    def jugar_nivel(self, nivel):
        quiz = self.manager.get_screen("quiz")
        if quiz.iniciar_nivel(self.fase, self.carrera, self.tema, nivel):
            self.manager.current = "quiz"

    def volver(self):
        self.manager.current = "temas"
