from kivy.properties import NumericProperty, StringProperty
from kivy.utils import escape_markup

from app import fuentes, progreso
from app.catalogo import ESTILOS, FASES, PREGUNTAS_POR_NIVEL, PUNTOS_BASE, TEMA_MIXTO
from app.colores import hex_a_rgba, texto_sobre
from app.pantallas.base import PantallaConFondo, color_o_nada
from app.preguntas import obtener_preguntas, ruta_imagen


class PantallaQuiz(PantallaConFondo):
    texto_progreso = StringProperty("")
    titulo_etapa = StringProperty("")
    pregunta_texto = StringProperty("")
    mensaje = StringProperty("")
    fuente_texto = StringProperty("")
    imagen = StringProperty("")
    puntos = NumericProperty(0)
    racha = NumericProperty(0)
    progreso_valor = NumericProperty(0)
    tam_pregunta = NumericProperty(21)
    tam_opcion = NumericProperty(16)
    alto_opcion = NumericProperty(58)

    # Qué se está jugando (esta pantalla es la "fuente de la verdad" para repetir nivel)
    fase = ""
    carrera = ""
    tema = ""
    nivel = 1

    def iniciar_nivel(self, fase, carrera, tema, nivel):
        """Arranca una partida. Devuelve True si pudo, False si no está permitido."""
        if not progreso.puede_jugar(fase, carrera, tema, nivel):
            return False
        preguntas = obtener_preguntas(fase, carrera, tema, nivel, PREGUNTAS_POR_NIVEL)
        if not preguntas:
            return False

        self.estilo = ESTILOS[fase]
        self.aplicar_fase(fase)
        self.titulo_etapa = FASES[fase]["nombre"].upper()
        self.tam_pregunta = self.estilo["tam_pregunta"]
        self.tam_opcion = self.estilo["tam_opcion"]
        self.alto_opcion = self.estilo["alto_opcion"]

        self.fase, self.carrera, self.tema, self.nivel = fase, carrera, tema, nivel
        self.preguntas = preguntas
        self.indice = 0
        self.aciertos = 0
        self.mejor_racha = 0
        self.puntos = 0
        self.racha = 0
        self.bloqueado = False
        self.mostrar_pregunta()
        return True

    def reiniciar(self):
        """Vuelve a jugar el mismo nivel y tema (botón 'Jugar otra vez')."""
        return self.iniciar_nivel(self.fase, self.carrera, self.tema, self.nivel)

    def mostrar_pregunta(self):
        pregunta = self.preguntas[self.indice]
        self.texto_progreso = f"Pregunta {self.indice + 1} de {len(self.preguntas)}"
        self.progreso_valor = (self.indice + 1) / len(self.preguntas)
        self.pregunta_texto = pregunta["pregunta"]
        self.ids.imagen_flota.configurar(self.fase)
        self.imagen = ruta_imagen(pregunta.get("imagen", ""))
        self.ids.imagen_flota.iniciar()   # también si la imagen es la misma que la anterior
        self.mensaje = ""
        self.fuente_texto = ""
        self.bloqueado = False

        colores = self.estilo["opciones"]
        letra = fuentes.nombre(self.estilo["fuente_texto"])
        for i in range(4):
            boton = self.ids[f"op{i}"]
            boton.text = pregunta["opciones"][i]
            boton.background_color = hex_a_rgba(colores[i % len(colores)])
            boton.color = hex_a_rgba(self.estilo["texto_opcion"])
            boton.borde_color = color_o_nada(self.estilo["borde_opcion"])
            boton.font_name = letra

        self.ids.btn_siguiente.opacity = 0
        self.ids.btn_siguiente.disabled = True

    def _pintar(self, boton, color_hex, nota):
        boton.background_color = hex_a_rgba(color_hex)
        boton.color = hex_a_rgba(texto_sobre(color_hex))
        boton.borde_color = [0, 0, 0, 0]
        boton.text += f"\n({nota})"   # además del color, el texto dice cuál es cuál

    def _explicacion(self, pregunta, elegida, correcta):
        """Texto al responder: correcta/incorrecta + POR QUÉ + definición. La fuente va aparte, abajo."""
        e = escape_markup
        bien, mal = self.estilo["bien"], self.estilo["mal"]
        por_que = pregunta.get("por_que")
        definicion = pregunta.get("explicacion", "")
        if elegida == correcta:
            partes = [f"[color={bien}][b]¡Correcto![/b][/color]"]
        else:
            partes = [f"[color={mal}][b]Incorrecto[/b][/color]",
                      "Respuesta correcta: [b]" + e(pregunta["opciones"][correcta]) + "[/b]"]
            if por_que:
                partes.append("Por qué tu respuesta no es: " + e(por_que[elegida]))
        motivo = por_que[correcta] if por_que else definicion
        if definicion and definicion != motivo:
            partes += ["Por qué: " + e(motivo), "Definición: " + e(definicion)]
        else:   # el banco guarda una sola explicación: sirve de motivo y de definición
            partes.append("Por qué y definición: " + e(motivo))
        return "\n".join(partes)

    def _fuente(self, pregunta):
        return "[i]Fuente: " + escape_markup(pregunta["fuente"]) + "[/i]" if pregunta.get("fuente") else ""

    def on_leave(self, *_):
        self.ids.imagen_flota.detener()    # no gasta batería cuando no se ve

    def responder(self, elegida):
        if self.bloqueado:  # evita contestar dos veces la misma pregunta
            return
        self.bloqueado = True

        pregunta = self.preguntas[self.indice]
        correcta = pregunta["correcta"]

        if elegida == correcta:
            self.aciertos += 1
            self.racha += 1
            self.puntos += PUNTOS_BASE * self.nivel  # niveles más difíciles dan más puntos
            self.mejor_racha = max(self.mejor_racha, self.racha)
        else:
            self.racha = 0
            self._pintar(self.ids[f"op{elegida}"], self.estilo["mal"], "tu respuesta")
        self.mensaje = self._explicacion(pregunta, elegida, correcta)
        self.fuente_texto = self._fuente(pregunta)

        self._pintar(self.ids[f"op{correcta}"], self.estilo["bien"], "correcta")

        es_ultima = self.indice + 1 >= len(self.preguntas)
        self.ids.btn_siguiente.text = "Ver resultado" if es_ultima else "Siguiente"
        self.ids.btn_siguiente.opacity = 1
        self.ids.btn_siguiente.disabled = False

    def siguiente(self):
        if self.indice + 1 < len(self.preguntas):
            self.indice += 1
            self.mostrar_pregunta()
            return

        total = len(self.preguntas)
        resultado = self.manager.get_screen("resultado")
        info = progreso.guardar_resultado(
            self.fase, self.carrera, self.tema, self.nivel,
            self.puntos, self.aciertos, total,
            al_terminar=resultado.guardado_terminado,
        )
        resultado.mostrar(
            self.fase, self.carrera, self.tema, self.nivel,
            self.puntos, self.aciertos, total, self.mejor_racha, info,
        )
        self.manager.current = "resultado"

    def salir(self):
        self.manager.current = "carreras" if self.tema == TEMA_MIXTO else "niveles"
