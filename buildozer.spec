[app]

# App title shown on the Android home screen
title = AudioBlast

# Package name (lowercase, no spaces, must be unique)
package.name = audioblast

# Package domain (reverse domain style)
package.domain = org.audioblast

# Source directory
source.dir = .

# File types to include in the APK
source.include_exts = py,png,jpg,kv,atlas,json,wav,mp3,ogg,flac,m4a

# App version
version = 1.0

# Requirements - what Python packages to bundle
# Note: pyttsx3 does NOT work on Android - TTS is handled via pyjnius/Android API
requirements = python3==3.10.12,hostpython3==3.10.12,pygame==2.1.0,pyjnius==1.5.0

# Screen orientation
orientation = landscape

# Fullscreen mode
fullscreen = 1

# Android permissions the app needs
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,VIBRATE

# Target Android API (Android 13)
android.api = 33

# Minimum Android version supported (Android 5.0)
android.minapi = 21

# NDK version
android.ndk = 25b

# Auto-accept SDK licenses
android.accept_sdk_license = True

# CPU architecture - arm64-v8a covers all modern Android phones
android.arch = arm64-v8a

# Use a stable build-tools version (not rc/beta)
android.build_tools_version = 33.0.2

# Bootstrap - sdl2 is required for pygame
p4a.bootstrap = sdl2

[buildozer]

# 2 = verbose logging (helps debug issues)
log_level = 2

# Don't warn about root (GitHub Actions runs as root)
warn_on_root = 0
