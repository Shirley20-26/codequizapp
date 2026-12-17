"""Corre TODAS las pruebas sin Kivy y dice cuál falló.   python pruebas/todas.py"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PRUEBAS = ["chequeo_pantallas", "prueba_catalogo", "prueba_estilos", "prueba_imagenes", "prueba_firebase",
           "prueba_asistente", "prueba_admin", "prueba_yavirac", "prueba_final"]
mal = []
for nombre in PRUEBAS:
    r = subprocess.run([sys.executable, os.path.join(AQUI, nombre + ".py")], cwd=RAIZ, capture_output=True, text=True)
    ultima = (r.stdout.strip().splitlines() or ["(sin salida)"])[-1]
    print(("OK    " if r.returncode == 0 else "FALLÓ ") + nombre + "  ->  " + ultima)
    if r.returncode:
        mal.append(nombre)
        print(r.stdout[-800:], r.stderr[-800:])
r = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "validar_preguntas.py")], cwd=RAIZ, capture_output=True, text=True)
print(("OK    " if r.returncode == 0 else "FALLÓ ") + "validar_preguntas")
if r.returncode:
    mal.append("validar_preguntas")
print("\nTODO PASÓ" if not mal else "\nFALLARON: " + ", ".join(mal))
sys.exit(1 if mal else 0)
