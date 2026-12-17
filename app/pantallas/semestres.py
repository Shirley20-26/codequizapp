from kivy.properties import StringProperty

from app import preguntas
from app.catalogo import ESTILOS, carreras_de, semestres_de, temas_del_semestre
from app.pantallas.base import PantallaConFondo, crear_boton

COLOR_BLOQUEADO = "#64748B"


class PantallaSemestres(PantallaConFondo):
    """Carrera > SEMESTRE. Solo para usuarios registrados."""
    titulo = StringProperty("")
    subtitulo = StringProperty("")
    fase = "universidad"
    carrera = ""

    def abrir(self, fase, carrera):
        self.fase, self.carrera = fase, carrera

    def on_pre_enter(self):
        self.aplicar_fase(self.fase)
        estilo = ESTILOS[self.fase]
        self.titulo = carreras_de(self.fase)[self.carrera]["nombre"]
        self.subtitulo = "Elige tu semestre"
        caja = self.ids.contenedor
        caja.clear_widgets()
        for n, datos in semestres_de(self.fase, self.carrera).items():
            temas = temas_del_semestre(self.fase, self.carrera, n)
            con = [k for k in temas if preguntas.hay_preguntas(self.fase, self.carrera, k, 1)]
            if temas:
                detalle = f"{len(con)} de {len(temas)} materias con preguntas"
            else:
                detalle = "Solo " + ", ".join(datos["otros"])
            if datos["otros"] and temas:
                detalle += "\n(" + ", ".join(datos["otros"]) + ": sin preguntas)"
            boton = crear_boton(estilo, n - 1, f"{n}.º semestre\n{detalle}", 84, fuente=estilo["tam_opcion"],
                                fondo=None if con else COLOR_BLOQUEADO)
            boton.disabled = not con
            boton.bind(on_release=lambda _b, s=n: self.elegir(s))
            caja.add_widget(boton)

    def elegir(self, semestre):
        self.manager.get_screen("temas").abrir(self.fase, self.carrera, semestre)
        self.manager.current = "temas"

    def volver(self):
        self.manager.current = "carreras"
