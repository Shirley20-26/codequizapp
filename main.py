"""Punto de entrada de CodeQuiz. El programa está en principal.py.
Aquí solo se vigila el arranque: si la app se cierra sola, la próxima vez que se abra muestra POR QUÉ
(así se puede leer en el teléfono, sin cables ni computadora). Si Python atrapa un error, también lo muestra."""
import sys
import traceback

import diagnostico


def _mostrar(titulo, texto):
    print("\n===== " + titulo + " =====\n" + texto)
    from kivy.app import App
    from kivy.metrics import dp, sp
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView

    class PantallaError(App):
        title = "CodeQuiz"

        def build(self):
            raiz = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
            raiz.add_widget(Label(text=titulo, font_size=sp(15), bold=True, size_hint_y=None, height=dp(110),
                                  color=(1, 0.85, 0.3, 1), halign="center", valign="middle"))
            desplazable = ScrollView()
            detalle = Label(text=texto[-3500:], font_size=sp(11), size_hint_y=None, halign="left", valign="top")
            detalle.bind(width=lambda w, ancho: setattr(w, "text_size", (ancho - dp(8), None)))
            detalle.bind(texture_size=lambda w, tam: setattr(w, "height", tam[1] + dp(20)))
            desplazable.add_widget(detalle)
            raiz.add_widget(desplazable)
            return raiz

        def on_pause(self):
            return True

    PantallaError().run()


def main():
    # 1. ¿La última vez se cerró sola al abrir? Entonces se muestra el informe (una sola vez).
    informe = diagnostico.informe_previo()
    if informe:
        diagnostico.limpiar()
        try:
            _mostrar("La última vez CodeQuiz se cerró al abrir.\nToma una foto de esta pantalla y envíala.\n"
                     "Después cierra y vuelve a abrir la app.", informe)
        except BaseException:   # noqa: BLE001  (si ni siquiera hay ventana, no hay nada más que hacer)
            pass
        return

    # 2. Arranque normal, vigilado
    diagnostico.iniciar()
    try:
        from principal import CodeQuizApp
        CodeQuizApp().run()
    except SystemExit as salida:
        if salida.code in (0, None):
            return
        _error_de_arranque(traceback.format_exc())
    except Exception:   # noqa: BLE001
        _error_de_arranque(traceback.format_exc())


def _error_de_arranque(texto):
    diagnostico.guardar_error(texto)
    diagnostico.arranque_ok()
    try:
        _mostrar("CodeQuiz no pudo arrancar.\nToma una foto de esta pantalla y envíala.", texto)
    except BaseException:   # noqa: BLE001
        pass


if __name__ == "__main__":
    main()
