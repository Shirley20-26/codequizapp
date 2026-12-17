[app]
title = CodeQuiz
package.name = codequiz
package.domain = org.codequiz
source.dir = .
source.include_exts = py,png,jpg,gif,kv,json,ttf,otf
source.exclude_dirs = functions, pruebas, herramientas, venv, .git, .buildozer, bin, __pycache__
source.exclude_patterns = LEEME*, *.md, firestore.rules, config_ejemplo.json, requirements.txt
version = 1.0.0

# sqlite3: la app lo importa para migrar una base vieja; certifi+openssl: conexión segura con Firebase
# Sin pin de versión en python3/hostpython3: p4a usa la que trae por defecto (más estable)
requirements = python3,kivy==2.3.1,pillow,certifi,openssl,sqlite3

orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/assets/img/asistente/colegio.png

# Solo internet. La app no pide cámara, contactos, ubicación ni almacenamiento.
android.permissions = INTERNET
android.api = 33
android.minapi = 24
android.sdk = 33
android.ndk = 25b
android.build_tools_version = 33.0.2
p4a.fork = kivy
p4a.branch = master
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
# Seguridad: que Android NO copie los datos de la app (token de sesión) a copias de seguridad en la nube
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
