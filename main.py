"""Mobil Site Yönetim Sistemi — Depo kökünden Flet istemcisini başlatır.

Kullanım (depo kökünden):
    .\\.venv\\Scripts\\python.exe main.py

Not: Merkezi FastAPI sunucusu ayrı bir terminalde çalıştırılır.
APK derlemesi için bağımsız giriş noktası `mobile/main.py` dosyasıdır.
"""

from __future__ import annotations

from mobile.site_ui.app import run


if __name__ == "__main__":
    run()
