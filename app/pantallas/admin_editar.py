from kivy.properties import StringProperty

from app import administracion, ventanas
from app.hilos import en_hilo
from app.pantallas.base import PantallaConFondo


class PantallaAdminEditar(PantallaConFondo):
    """Formulario para crear o editar una pregunta (y eliminarla / restaurarla)."""
    titulo = StringProperty("")
    estado = StringProperty("")
    texto_eliminar = StringProperty("")
    clave = None
    pregunta = None
    ocupado = False

    def abrir(self, clave, pregunta=None):
        self.clave, self.pregunta = clave, pregunta

    def on_pre_enter(self):
        self.aplicar_fase("colegio")
        ids, p = self.ids, self.pregunta or {}
        ids.f_pregunta.text = p.get("pregunta", "")
        opciones, por_que = p.get("opciones") or [""] * 4, p.get("por_que") or [""] * 4
        for i in range(4):
            ids[f"f_op{i}"].text = opciones[i]
            ids[f"f_pq{i}"].text = por_que[i]
        ids.sp_correcta.text = "ABCD"[p.get("correcta", 0)]
        ids.f_explicacion.text = p.get("explicacion", "")
        ids.f_fuente.text = p.get("fuente", "")
        ids.f_imagen.text = p.get("imagen", "")
        self.titulo = f"Editar pregunta #{p['id']}" if p else "Nueva pregunta"
        self.texto_eliminar = (("Restaurar pregunta" if p.get("eliminada") else "Eliminar pregunta") if p else "")
        self.estado = ("En Universidad escribe también 'por qué' de las 3 opciones incorrectas."
                       if self.clave[0] == "universidad" else "")
        self.ocupado = False

    def _leer(self):
        ids = self.ids
        fase, carrera, tema, nivel = self.clave
        p = {"fase": fase, "carrera": carrera, "tema": tema, "nivel": nivel,
             "pregunta": ids.f_pregunta.text, "opciones": [ids[f"f_op{i}"].text for i in range(4)],
             "correcta": "ABCD".index(ids.sp_correcta.text), "explicacion": ids.f_explicacion.text,
             "fuente": ids.f_fuente.text, "imagen": ids.f_imagen.text.strip(),
             "por_que": [ids[f"f_pq{i}"].text for i in range(4)]}
        if self.pregunta:
            p["id"] = self.pregunta["id"]
        return p

    def guardar(self):
        if self.ocupado:
            return
        p = self._leer()
        error = administracion.validar_pregunta(p)       # aviso inmediato, sin esperar internet
        if error:
            self.estado = error
            return
        self.ocupado = True
        self.estado = "Guardando..."
        en_hilo(lambda: administracion.guardar_pregunta(p), self._terminado)

    def eliminar(self):
        if self.ocupado or not self.pregunta:
            return
        eliminar = not self.pregunta.get("eliminada")
        ventanas.mostrar_confirmacion(
            "colegio", "Eliminar pregunta" if eliminar else "Restaurar pregunta",
            "Dejará de salir en los quiz de todos. Puedes restaurarla cuando quieras." if eliminar
            else "Volverá a salir en los quiz de todos.",
            "Eliminar" if eliminar else "Restaurar", lambda: self._eliminar(eliminar))

    def _eliminar(self, eliminar):
        self.ocupado = True
        self.estado = "Guardando..."
        pregunta = self.pregunta
        en_hilo(lambda: administracion.eliminar_pregunta(pregunta, eliminar), self._terminado)

    def _terminado(self, resultado, error):
        self.ocupado = False
        if error:
            self.estado = administracion.mensaje_de_error(error)
            return
        self.volver()

    def volver(self):
        self.manager.current = "admin_preguntas"
