"""Para que la app no se congele: el trabajo con internet se hace en otro hilo
y el resultado vuelve a la pantalla principal cuando termina."""
import threading


def _en_principal(funcion):
    try:
        from kivy.clock import Clock
        Clock.schedule_once(lambda _dt: funcion(), 0)
    except Exception:          # sin Kivy (pruebas): se llama directo
        funcion()


def en_hilo(trabajo, al_terminar=None):
    """Ejecuta trabajo() en segundo plano. Al terminar llama a al_terminar(resultado, error)."""
    def correr():
        resultado, error = None, None
        try:
            resultado = trabajo()
        except Exception as e:  # noqa: BLE001 - el error se entrega a la pantalla
            error = e
        if al_terminar:
            _en_principal(lambda: al_terminar(resultado, error))

    hilo = threading.Thread(target=correr, daemon=True)
    hilo.start()
    return hilo
