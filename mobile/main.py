"""Mobil Site Yönetim Sistemi — Bağımsız Android APK giriş noktası.

Bu dosya yalnızca `mobile/` paketini kullanır; sunucu `src/` kodunu veya
analiz bağımlılıklarını (pandas, matplotlib, reportlab) kesinlikle import etmez.
"""

from __future__ import annotations

import sys
from pathlib import Path

_MOBILE_DIR = str(Path(__file__).resolve().parent)
if _MOBILE_DIR not in sys.path:
    sys.path.insert(0, _MOBILE_DIR)

from site_ui.app import run


if __name__ == "__main__":
    run()
