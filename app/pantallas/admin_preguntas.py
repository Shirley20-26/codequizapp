from kivy.properties import StringProperty
from kivy.utils import escape_markup

from app import administracion
from app.catalogo import ESTILOS, FASES, PREGUNTAS_POR_NIVEL, carreras_de, temas_de
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo, crear_boton

ETAPAS = {FASES[f]["nombre"]: f for f in FASES}
COLOR_ELIMINADA = "#64748B"


class PantallaAdminPreguntas(PantallaConFondo):
    """Elegir etapa > carrera > materia > nivel y ver/editar sus preguntas."""
    estado = StringProperty("")
    clave = None
    _poblando = False
    _carreras = {}
    _materias = {}

    def on_pre_enter(self):
        self.aplicar_fase("colegio")
        if self.clave is None:
            self._poblando = True
            self.ids.sp_etapa.values = list(ETAPAS)
            self.ids.sp_etapa.text = list(ETAPAS)[0]
            self._poblando = False
            self.cambio("etapa")
        else:
            self.cargar()      # al volver de editar, se actualiza la lista

    def cambio(self, origen):
        """Un selector cambió: se rellenan los de abajo y se recarga la lista."""
        if self._poblando:
            return
        self._poblando = True
        try:
            fase = ETAPAS.get(self.ids.sp_etapa.text)
            if fase is None:
                return
            if origen == "etapa":
                self._carreras = {c["nombre"]: k for k, c in carreras_de(fase).items() if c["temas"]}
                self.ids.sp_carrera.values = list(self._carreras)
                self.ids.sp_carrera.text = list(self._carreras)[0]
            carrera = self._carreras.get(self.ids.sp_carrera.text) or next(iter(self._carreras.values()))
            if origen in ("etapa", "carrera"):
                self._materias = {}
                for k, t in temas_de(fase, carrera).items():
                    etiqueta = f"S{t['semestre']} · {t['nombre']}" if fase == "universidad" else t["nombre"]
                    self._materias[etiqueta] = k
                self.ids.sp_materia.values = list(self._materias)
                self.ids.sp_materia.text = list(self._materias)[0]
            tema = self._materias.get(self.ids.sp_materia.text) or next(iter(self._materias.values()))
            if origen in ("etapa", "carrera", "materia"):
                niveles = [str(n) for n in temas_de(fase, carrera)[tema]["niveles"]]
                self.ids.sp_nivel.values = niveles
                self.ids.sp_nivel.text = niveles[0]
            self.clave = (fase, carrera, tema, int(self.ids.sp_nivel.text))
        finally:
            self._poblando = False
        self.cargar()

    def cargar(self):
        clave = self.clave
        self.estado = "Cargando preguntas..."
        en_hilo(lambda: administracion.preguntas_de(*clave), lambda r, error: self._listo(clave, r, error))

    def _listo(self, clave, lista, error):
        if clave != self.clave:        # ya cambió el filtro: esta respuesta quedó vieja
            return
        if error:
            self.estado = administracion.mensaje_de_error(error)
            return
        caja = self.ids.contenedor
        caja.clear_widgets()
        estilo = ESTILOS["colegio"]
        for i, p in enumerate(lista):
            texto = f"#{p['id']}  " + escape_markup(p["pregunta"][:90]) + ("  (ELIMINADA)" if p["eliminada"] else "")
            boton = crear_boton(estilo, i, texto, 64, fuente=estilo["tam_opcion"],
                                fondo=COLOR_ELIMINADA if p["eliminada"] else None)
            boton.bind(on_release=lambda _b, pregunta=p: self.editar(pregunta))
            caja.add_widget(boton)
        activas = sum(1 for p in lista if not p["eliminada"])
        aviso = f"  ¡Cuidado! Se necesitan al menos {PREGUNTAS_POR_NIVEL}." if activas < PREGUNTAS_POR_NIVEL else ""
        self.estado = f"{len(lista)} preguntas ({activas} activas).{aviso}"

    def editar(self, pregunta):
        self.manager.get_screen("admin_editar").abrir(self.clave, pregunta)
        self.manager.current = "admin_editar"

    def nueva(self):
        self.manager.get_screen("admin_editar").abrir(self.clave, None)
        self.manager.current = "admin_editar"

    def volver(self):
        self.manager.current = "admin"
