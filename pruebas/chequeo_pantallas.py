"""Revisa las pantallas SIN abrir Kivy: que todo importe, que cada root.algo de los .kv exista en Python,
que los id coincidan y que no haya tabuladores. Ejecutar:  python pruebas/chequeo_pantallas.py"""
import ast
import glob
import importlib
import os
import re
import sys
import types

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)


def modulo(nombre, **atributos):
    m = types.ModuleType(nombre)
    m.__dict__.update(atributos)
    sys.modules[nombre] = m


class _Base:
    def __init__(self, *a, **k):
        pass

    def bind(self, **k):
        pass


prop = lambda *a, **k: None  # noqa: E731
for n in ("kivy", "kivy.uix", "kivy.core"):
    modulo(n)
modulo("kivy.factory", Factory=types.SimpleNamespace())
modulo("kivy.metrics", dp=lambda x: x, sp=lambda x: x)
modulo("kivy.properties", ListProperty=prop, StringProperty=prop, NumericProperty=prop, BooleanProperty=prop, ObjectProperty=prop)
modulo("kivy.uix.screenmanager", Screen=type("Screen", (_Base,), {}), ScreenManager=_Base, FadeTransition=_Base)
modulo("kivy.graphics", Color=_Base, Line=_Base, RoundedRectangle=_Base)
modulo("kivy.clock", Clock=types.SimpleNamespace(schedule_once=lambda *a, **k: None))
modulo("kivy.animation", Animation=_Base)
modulo("kivy.graphics.texture", Texture=_Base)
modulo("kivy.uix.widget", Widget=type("Widget", (_Base,), {}))
modulo("kivy.uix.behaviors", ButtonBehavior=type("ButtonBehavior", (_Base,), {}))
for n, c in (("boxlayout", "BoxLayout"), ("floatlayout", "FloatLayout"), ("button", "Button"), ("label", "Label"), ("popup", "Popup"), ("image", "Image"), ("modalview", "ModalView"), ("textinput", "TextInput")):
    modulo(f"kivy.uix.{n}", **{c: _Base})
modulo("kivy.app", App=type("App", (_Base,), {}))
modulo("kivy.base", ExceptionHandler=_Base,
       ExceptionManager=types.SimpleNamespace(add_handler=lambda h: None, PASS=1))
modulo("kivy.core.window", Window=types.SimpleNamespace(size=None))
modulo("kivy.lang", Builder=types.SimpleNamespace())
modulo("kivy.utils", platform="linux", escape_markup=lambda s: s)

mods = ["app." + os.path.basename(f)[:-3] for f in sorted(glob.glob(RAIZ + "/app/*.py")) if "__init__" not in f]
mods += ["app.pantallas." + os.path.basename(f)[:-3] for f in sorted(glob.glob(RAIZ + "/app/pantallas/*.py"))
         if "__init__" not in f] + ["main"]
for m in mods:
    importlib.import_module(m)
print("OK  importan sin errores:", len(mods), "módulos (incluido main.py)")


def miembros(ruta_py, clase):
    arbol = ast.parse(open(ruta_py, encoding="utf-8").read())
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ClassDef) and nodo.name == clase:
            for x in nodo.body:
                if isinstance(x, ast.FunctionDef):
                    nombres.add(x.name)
                if isinstance(x, ast.Assign):
                    nombres |= {t.id for t in x.targets if isinstance(t, ast.Name)}
            if any(isinstance(b, ast.Name) and b.id == "PantallaConFondo" for b in nodo.bases):
                nombres |= miembros(RAIZ + "/app/pantallas/base.py", "PantallaConFondo")
    return nombres


problemas = []
for kv in sorted(glob.glob(RAIZ + "/kv/*.kv")):
    texto = open(kv, encoding="utf-8").read()
    if "\t" in texto:
        problemas.append(f"{kv}: tiene tabuladores")
    m = re.search(r"^<(Pantalla\w+)>:", texto, re.M)
    if not m:
        continue
    py = RAIZ + "/app/pantallas/" + os.path.basename(kv)[:-3] + ".py"
    faltan = set(re.findall(r"root\.(\w+)", texto)) - miembros(py, m.group(1))
    ids_kv = set(re.findall(r"^\s+id:\s*(\w+)", texto, re.M))
    codigo = open(py, encoding="utf-8").read()
    usados = set(re.findall(r"self\.ids\.(\w+)", codigo))
    for lista in re.findall(r"CAMPOS = \((.*?)\)", codigo, re.S):
        usados |= set(re.findall(r'"(\w+)"', lista))
    if re.search(r'self\.ids\[f"op', codigo):
        usados |= {f"op{i}" for i in range(4)}
    sin_id = {i for i in usados if i not in ids_kv}
    if faltan or sin_id:
        problemas.append(f"{os.path.basename(kv)}: root.* sin definir {faltan} | ids sin KV {sin_id}")
print("OK  root.* e ids de los .kv coinciden con Python" if not problemas else "PROBLEMAS: " + "; ".join(problemas))
sys.exit(1 if problemas else 0)
