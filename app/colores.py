"""Ayudas de color. Todo en hexadecimal (#RRGGBB) para que sea fácil de leer."""


def hex_a_rgba(codigo, alfa=1.0):
    c = codigo.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return [r, g, b, alfa]


def luminancia(codigo):
    r, g, b, _ = hex_a_rgba(codigo)
    return 0.299 * r + 0.587 * g + 0.114 * b


def texto_sobre(codigo):
    """Elige texto oscuro o blanco según el fondo, para que siempre se lea bien."""
    return "#101828" if luminancia(codigo) > 0.6 else "#FFFFFF"


def _luz(codigo):
    """Luminancia relativa (WCAG)."""
    def canal(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b, _ = hex_a_rgba(codigo)
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste(a, b):
    """Razón de contraste entre dos colores (1 a 21). Texto normal: 4,5 o más; texto grande: 3 o más."""
    la, lb = sorted((_luz(a), _luz(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
