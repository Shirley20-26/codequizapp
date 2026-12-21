"""Punto de entrada de CodeQuiz. El programa está en principal.py.
Aquí solo se atrapan los errores de arranque: si algo falla, en vez de cerrarse la app
muestra el error en pantalla (así se puede leer en el teléfono, sin cables ni computadora)."""
import os
import traceback


def _guardar(texto):
    try:
        carpeta = os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")
        with open(os.path.join(carpeta, "errores_arranque.log"), "a", encoding="utf-8") as archivo:
            archivo.write(texto + "\n")
    except Exception:   # noqa: BLE001
        pass


def _mostrar_error(texto):
    _guardar(texto)
    print("\n===== ERROR AL ARRANCAR =====\n" + texto)
    from kivy.app import App
    from kivy.metrics import dp, sp
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView

    class PantallaError(App):
        title = "CodeQuiz"

        def build(self):
            raiz = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
            raiz.add_widget(Label(
                text="CodeQuiz no pudo arrancar.\nToma una foto de esta pantalla y envíala.",
                font_size=sp(16), bold=True, size_hint_y=None, height=dp(70), color=(1, 0.85, 0.3, 1)))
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
    try:
        from principal import CodeQuizApp
        CodeQuizApp().run()
    except Exception:   # noqa: BLE001
        texto = traceback.format_exc()
        try:
            _mostrar_error(texto)
        except Exception:   # noqa: BLE001  (si ni siquiera se puede mostrar, queda en el archivo y en logcat)
            _guardar(texto)
            raise


if __name__ == "__main__":
    main()
