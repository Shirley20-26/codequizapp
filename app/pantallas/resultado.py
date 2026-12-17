from kivy.properties import BooleanProperty, ListProperty, StringProperty

from app import auth
from app.catalogo import (
    COLORES_MEDALLA, TEMA_MIXTO, icono_medalla, nombre_medalla, minimo_aprobar, tipo_medalla, total_niveles,
)
from app.colores import hex_a_rgba
from app.catalogo import ESTILOS
from app.pantallas.base import PantallaConFondo


class PantallaResultado(PantallaConFondo):
    titulo = StringProperty("")
    detalle = StringProperty("")
    racha_texto = StringProperty("")
    invitacion = StringProperty("")
    texto_medalla = StringProperty("")
    icono_medalla = StringProperty("")
    texto_record = StringProperty("")
    estado_guardado = StringProperty("")
    color_medalla = ListProperty([1, 1, 1, 1])
    color_borde = ListProperty([1, 1, 1, 1])
    es_invitado = BooleanProperty(True)
    hay_medalla = BooleanProperty(False)
    hay_siguiente = BooleanProperty(False)

    def mostrar(self, fase, carrera, tema, nivel, puntos, aciertos, total, mejor_racha, info):
        self.aplicar_fase(fase)
        self.color_borde = hex_a_rgba(ESTILOS[fase]["titulo"])
        self.es_invitado = auth.usuario_actual() is None

        superado = info["superado"]
        self.titulo = "¡Nivel superado!" if superado else "¡Buen intento!"
        self.detalle = f"Aciertos: {aciertos} de {total}\nPuntos: {puntos}"
        self.racha_texto = f"¡Tienes una racha de {mejor_racha}!"
        self.texto_record = "¡Nuevo récord!" if info["record"] else ""
        self.estado_guardado = "Guardando tu progreso..." if info["guardado"] else ""

        # Medalla
        self.hay_medalla = info["tiene_medalla"]
        self.hay_siguiente = False
        if self.hay_medalla:
            niveles = total_niveles(fase, carrera, tema)
            tipo = tipo_medalla(nivel, niveles)
            self.color_medalla = list(COLORES_MEDALLA[tipo])
            self.icono_medalla = icono_medalla(fase, tipo)
            self.texto_medalla = f"¡{nombre_medalla(fase, tipo)}!"
            self.hay_siguiente = nivel < niveles
        else:
            self.texto_medalla = ""

        # Mensaje inferior
        if self.es_invitado:
            self.invitacion = "Regístrate para guardar tu progreso y ganar medallas"
        elif tema == TEMA_MIXTO:
            self.invitacion = "Modo aleatorio: practica sin niveles ni medallas. ¡Juega otra vez!"
        elif info["medalla_nueva"]:
            self.invitacion = "¡Ganaste una medalla nueva!"
        elif superado:
            self.invitacion = "Ya tenías esta medalla."
        else:
            self.invitacion = (f"Necesitas {minimo_aprobar(total)} aciertos para ganar "
                               "la medalla. ¡Tú puedes!")

    def guardado_terminado(self, ok, mensaje):
        """Lo llama progreso.py cuando Firestore confirma (o falla) el guardado."""
        if ok:
            self.estado_guardado = "Progreso guardado."
        else:
            self.estado_guardado = f"{mensaje} Tu progreso se enviará cuando haya conexión."

    def ir_a_registro(self):
        self.manager.current = "registro"

    def siguiente_nivel(self):
        quiz = self.manager.get_screen("quiz")
        if quiz.iniciar_nivel(quiz.fase, quiz.carrera, quiz.tema, quiz.nivel + 1):
            self.manager.current = "quiz"
        else:
            self.invitacion = "No se pudo abrir el siguiente nivel. Vuelve a la lista de niveles."

    def jugar_otra_vez(self):
        """Repite el MISMO nivel y tema. No toca la sesión ni el progreso guardado."""
        quiz = self.manager.get_screen("quiz")
        if quiz.reiniciar():
            self.manager.current = "quiz"
        else:
            self.invitacion = "No se pudo iniciar el nivel. Vuelve a la lista de niveles."

    def volver(self):
        mixto = self.manager.get_screen("quiz").tema == TEMA_MIXTO
        self.manager.current = "carreras" if mixto else "niveles"
