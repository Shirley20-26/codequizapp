[app]
title = CodeQuiz
package.name = codequiz
package.domain = org.codequiz
source.dir = .
source.include_exts = py,png,jpg,gif,kv,json,ttf,otf
source.exclude_dirs = functions, pruebas, herramientas, venv, .git, .github, .buildozer, bin, __pycache__
source.exclude_patterns = LEEME*, *.md, firestore.rules, firebase.json, config_ejemplo.json, requirements.txt, test_*.py
version = 1.0.0

# sqlite3: la app lo importa para migrar una base vieja; certifi+openssl: conexión segura con Firebase
requirements = python3,kivy==2.3.1,pillow,certifi,openssl,sqlite3, filetype

orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/assets/img/asistente/colegio.png

# Solo internet. La app no pide cámara, contactos, ubicación ni almacenamiento.
android.permissions = INTERNET
android.api = 33
android.minapi = 24
android.ndk = 25b
# El SDK y el NDK los trae el workflow (ANDROIDSDK / ANDROIDNDK); Buildozer no los actualiza
android.skip_update = True
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a
# Seguridad: que Android NO copie los datos de la app (token de sesión) a copias de seguridad en la nube
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
