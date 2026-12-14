"""Mobil Site Yönetim Sistemi — 2026 Kömür-Siyah & Dumanlı Gri + Buz-Turkuaz Tasarım Sistemi (Geliştirici B).

Referans tasarım diline birebir uyumlu sofistike palet:
- Mat Kömür-Siyah Zemin: #1B1F22
- Dumanlı Gri Buzlu Kart Yüzeyleri: #3B4248 / #464F55 (ince #5C666D kenar ışıltısı)
- Derin Siyah Yüzen Alt Dock: #131618 (aktif sekme saf beyaz #FFFFFF)
- İmza Buz-Turkuaz Grafik & Öne Çıkan Kart: #BDDCE0 / #CFE7EA
- Net Fildişi Beyaz Tipografi: #F5F7F8
"""

from __future__ import annotations

import flet as ft

# Mat Kömür-Siyah Zemin ve Dumanlı Gri Yüzeyler
BACKGROUND = "#1B1F22"
FRAME_BACKDROP = "#111417"
SURFACE = "#3B4248"
SURFACE_ELEVATED = "#485158"
SURFACE_ALT = "#262B2F"
DOCK_BG = "#131618"

# İnce Kenarlıklar
BORDER = "#566068"
BORDER_SUBTLE = "#444C53"

# İmza Kömür & Buz-Turkuaz Vurgular
NAVY_DEEP = "#181C1F"
NAVY_BRAND = "#18334F"
SECONDARY = "#117B79"
TEAL_BRIGHT = "#7CC4C8"
ICE_TURQUOISE = "#BDDCE0"
ICE_TURQUOISE_LIGHT = "#D2E9EC"
ICE_TURQUOISE_DARK = "#9AC4CA"

# Uyumlu Anlamsal Tokenlar (tüm alt ekranlarla yüksek kontrastlı uyum)
PRIMARY = "#F5F7F8"
PRIMARY_SOFT = "#353C41"
SECONDARY_SOFT = "#253D40"

# Tipografi Renkleri
TEXT_PRIMARY = "#F4F6F8"
TEXT_SECONDARY = "#CBD3D8"
TEXT_MUTED = "#9AA4AC"
TEXT_ON_ICE = "#15191C"

# Kömür-Gri Zemine Uyarlı Durum Renkleri
SUCCESS_BG = "#213B35"
SUCCESS_FG = "#7DE0C6"
WARNING_BG = "#3D3322"
WARNING_FG = "#F2C67E"
DANGER_BG = "#40262A"
DANGER_FG = "#F2A0A6"
INFO_BG = "#243742"
INFO_FG = "#A4D2E8"

# Grafik Tonları
CHART_BAR_PRIMARY = "#BDDCE0"
CHART_BAR_MUTED = "#67727A"
CHART_INCOME = "#7DE0C6"
CHART_EXPENSE = "#F2A0A6"
CHART_TRACK = "#2E3439"

# Yumuşak Gölgeler
CARD_SHADOW = [
    ft.BoxShadow(
        blur_radius=16,
        spread_radius=0,
        color="#3D000000",
        offset=ft.Offset(0, 6),
    )
]

DOCK_SHADOW = [
    ft.BoxShadow(
        blur_radius=24,
        spread_radius=1,
        color="#73000000",
        offset=ft.Offset(0, 8),
    )
]

FONT_DISPLAY = "Playfair Display"
FONT_SANS = "Plus Jakarta Sans"


def build_theme() -> ft.Theme:
    """Kömür-siyah & dumanlı gri Flet temasını döndürür."""
    return ft.Theme(
        color_scheme_seed=SECONDARY,
        font_family=FONT_SANS,
        use_material3=True,
    )


def status_style(status: str | None) -> tuple[str, str, ft.IconData]:
    """Durum koduna göre (arka plan, ön plan, ikon) üçlüsü döndürür."""
    code = (status or "").upper()
    if code in {"PAID", "APPROVED", "RESOLVED", "ACTIVE", "VALID", "INCOME"}:
        return SUCCESS_BG, SUCCESS_FG, ft.Icons.CHECK_CIRCLE_OUTLINE
    if code in {"OVERDUE", "REJECTED", "INVALID", "REVOKED", "EXPENSE", "FAILED"}:
        return DANGER_BG, DANGER_FG, ft.Icons.ERROR_OUTLINE
    if code in {"PARTIAL", "PENDING", "IN_PROGRESS", "NETWORK_ERROR"}:
        return WARNING_BG, WARNING_FG, ft.Icons.SCHEDULE
    return INFO_BG, INFO_FG, ft.Icons.INFO_OUTLINE
