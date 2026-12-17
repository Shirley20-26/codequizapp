from kivy.properties import StringProperty

from app import auth, progreso
from app.catalogo import (
    ESTILOS, FASES, TEMA_MIXTO, carreras_de, con_semestres, es_aleatoria, medallas_posibles,
)
from app.pantallas.base import PantallaConFondo, crear_boton


class PantallaCarreras(PantallaConFondo):
    """Elegir carrera (Colegio y Universidad).
    - Invitado en Universidad: entra directo a preguntas MEZCLADAS de toda la carrera.
    - Registrado: Carrera > Semestre > Materia > Preguntas."""
    titulo = StringProperty("")
    fase = "colegio"

    def abrir(self, fase):
        self.fase = fase

    def on_pre_enter(self):
        self.aplicar_fase(self.fase)
        estilo = ESTILOS[self.fase]
        self.titulo = f"{FASES[self.fase]['nombre']}: elige tu carrera"
        invitado = auth.usuario_actual() is None

        caja = self.ids.contenedor
        caja.clear_widgets()
        for i, (clave, carrera) in enumerate(carreras_de(self.fase).items()):
            if es_aleatoria(self.fase, clave):
                detalle = "Preguntas aleatorias de toda la carrera"
            elif invitado and self.fase == "universidad":
                detalle = "Preguntas mezcladas de toda la carrera"
            elif invitado:
                detalle = f"{len(carrera['temas'])} temas"
            else:
                ganadas = progreso.medallas_de_carrera(self.fase, clave)
                detalle = f"{ganadas} de {medallas_posibles(self.fase, clave)} medallas"
            boton = crear_boton(estilo, i, f"{carrera['nombre']}\n{detalle}", 72, fuente=estilo["tam_opcion"])
            boton.bind(on_release=lambda _b, c=clave: self.elegir(c))
            caja.add_widget(boton)

    def elegir(self, carrera):
        if es_aleatoria(self.fase, carrera) or (auth.usuario_actual() is None and self.fase == "universidad"):
            quiz = self.manager.get_screen("quiz")
            if quiz.iniciar_nivel(self.fase, carrera, TEMA_MIXTO, 1):
                self.manager.current = "quiz"
            return
        if con_semestres(self.fase, carrera):
            self.manager.get_screen("semestres").abrir(self.fase, carrera)
            self.manager.current = "semestres"
        else:
            self.manager.get_screen("temas").abrir(self.fase, carrera)
            self.manager.current = "temas"

    def volver(self):
        self.manager.current = "fases" if len(progreso.fases_disponibles()) > 1 else "menu"
