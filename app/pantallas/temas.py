from kivy.properties import StringProperty

from app import auth, preguntas, progreso
from app.catalogo import ESTILOS, FASES, temas_de, temas_del_semestre
from app.pantallas.base import PantallaConFondo, crear_boton

COLOR_BLOQUEADO = "#64748B"


class PantallaTemas(PantallaConFondo):
    """Elegir tema (Escuela/Colegio) o MATERIA de un semestre (Universidad)."""
    titulo = StringProperty("")
    subtitulo = StringProperty("")
    fase = "escuela"
    carrera = "general"
    semestre = None

    def abrir(self, fase, carrera, semestre=None):
        self.fase, self.carrera, self.semestre = fase, carrera, semestre

    def on_pre_enter(self):
        self.aplicar_fase(self.fase)
        estilo = ESTILOS[self.fase]
        info = FASES[self.fase]
        nombre_carrera = info["carreras"][self.carrera]["nombre"]
        if self.semestre:
            temas = temas_del_semestre(self.fase, self.carrera, self.semestre)
            self.titulo = "Elige la materia"
            self.subtitulo = f"{nombre_carrera} · {self.semestre}.º semestre"
        else:
            temas = temas_de(self.fase, self.carrera)
            self.titulo = "Elige un tema"
            self.subtitulo = nombre_carrera if info["con_carreras"] else ""
        invitado = auth.usuario_actual() is None

        caja = self.ids.contenedor
        caja.clear_widgets()
        for i, (clave, tema) in enumerate(temas.items()):
            total = len(tema["niveles"])
            hay = preguntas.hay_preguntas(self.fase, self.carrera, clave, 1)
            if not hay:
                detalle = "Próximamente"
            elif invitado:
                detalle = f"{total} niveles"
            else:
                ganadas = progreso.medallas_del_tema(self.fase, self.carrera, clave)
                detalle = f"{ganadas} de {total} medallas"
            boton = crear_boton(estilo, i, f"{tema['nombre']}\n{detalle}", 76, fuente=estilo["tam_opcion"],
                                fondo=None if hay else COLOR_BLOQUEADO)
            boton.disabled = not hay
            boton.bind(on_release=lambda _b, t=clave: self.elegir(t))
            caja.add_widget(boton)

    def elegir(self, tema):
        preguntas.precargar(self.fase, self.carrera, tema)   # baja las preguntas de Firestore en segundo plano
        self.manager.get_screen("niveles").abrir(self.fase, self.carrera, tema)
        self.manager.current = "niveles"

    def volver(self):
        if self.semestre:
            self.manager.current = "semestres"
        elif FASES[self.fase]["con_carreras"]:
            self.manager.current = "carreras"
        else:
            self.manager.current = "fases" if len(progreso.fases_disponibles()) > 1 else "menu"
