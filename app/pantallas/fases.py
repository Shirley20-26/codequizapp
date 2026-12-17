from kivy.properties import StringProperty

from app import auth, progreso
from app.catalogo import ESTILOS, FASES, carreras_de
from app.pantallas.base import PantallaConFondo, crear_boton


class PantallaFases(PantallaConFondo):
    """Elegir etapa (Escuela / Colegio / Universidad).
    El invitado ve las tres. Un usuario registrado solo ve la suya (según su edad)
    y esta pantalla se salta; ver ELEGIR_FASE_REGISTRADO en catalogo.py."""
    nota = StringProperty("")

    def on_pre_enter(self):
        usuario = auth.usuario_actual()
        self.aplicar_fase(usuario["fase"] if usuario else "marca")
        self.nota = "" if usuario else (
            "Estás como invitado: puedes probar el nivel 1 de cada tema. "
            "Regístrate para guardar tu progreso y desbloquear todos los niveles."
        )
        caja = self.ids.contenedor
        caja.clear_widgets()
        for fase in progreso.fases_disponibles():
            info = FASES[fase]
            # Cada botón usa el color de su propia etapa
            boton = crear_boton(
                ESTILOS[fase], 0, f"{info['nombre']}\n{info['edades']}", 76,
                fondo=ESTILOS[fase]["boton"], texto_color=ESTILOS[fase]["texto_boton"],
                borde=ESTILOS[fase]["borde_boton"],
            )
            boton.bind(on_release=lambda _b, f=fase: self.elegir(f))
            caja.add_widget(boton)

    def elegir(self, fase):
        if FASES[fase]["con_carreras"]:
            self.manager.get_screen("carreras").abrir(fase)
            self.manager.current = "carreras"
        else:
            carrera = next(iter(carreras_de(fase)))  # escuela: una sola, sin pantalla de carreras
            self.manager.get_screen("temas").abrir(fase, carrera)
            self.manager.current = "temas"

    def volver(self):
        self.manager.current = "menu" if auth.usuario_actual() else "inicio"
