"""Özel yüzen alt navigasyon çubuğu — varsayılan Material NavigationBar kullanmaz (Geliştirici B).

Koyu kapsül zemin üzerinde seçili sekme için parlak buz-beyaz kare kapsül,
pasif sekmeler için zarif minimal ikonlar kullanır.
"""

from __future__ import annotations

from dataclasses import dataclass

import flet as ft

from . import theme


@dataclass(frozen=True)
class NavTab:
    key: str
    label: str
    icon: ft.IconData
    selected_icon: ft.IconData


ROLE_TABS: dict[str, list[NavTab]] = {
    "ADMIN": [
        NavTab("ozet", "Özet", ft.Icons.GRID_VIEW_OUTLINED, ft.Icons.GRID_VIEW_ROUNDED),
        NavTab("finans", "Finans", ft.Icons.SHOW_CHART_ROUNDED, ft.Icons.SHOW_CHART_ROUNDED),
        NavTab("odemeler", "Ödemeler", ft.Icons.RECEIPT_LONG_OUTLINED, ft.Icons.RECEIPT_LONG_ROUNDED),
        NavTab("daireler", "Daireler", ft.Icons.APARTMENT_OUTLINED, ft.Icons.APARTMENT_ROUNDED),
        NavTab("menu", "Menü", ft.Icons.PERSON_OUTLINE_ROUNDED, ft.Icons.PERSON_ROUNDED),
    ],
    "RESIDENT": [
        NavTab("ozet", "Ana Sayfa", ft.Icons.GRID_VIEW_OUTLINED, ft.Icons.GRID_VIEW_ROUNDED),
        NavTab("aidatlar", "Aidat", ft.Icons.RECEIPT_LONG_OUTLINED, ft.Icons.RECEIPT_LONG_ROUNDED),
        NavTab("talepler", "Talepler", ft.Icons.BUILD_OUTLINED, ft.Icons.BUILD_ROUNDED),
        NavTab("profil", "Profil", ft.Icons.PERSON_OUTLINE_ROUNDED, ft.Icons.PERSON_ROUNDED),
    ],
    "AUDITOR": [
        NavTab("ozet", "Özet", ft.Icons.GRID_VIEW_OUTLINED, ft.Icons.GRID_VIEW_ROUNDED),
        NavTab("finans", "Finans", ft.Icons.SHOW_CHART_ROUNDED, ft.Icons.SHOW_CHART_ROUNDED),
        NavTab("odemeler", "Makbuzlar", ft.Icons.RECEIPT_LONG_OUTLINED, ft.Icons.RECEIPT_LONG_ROUNDED),
        NavTab("profil", "Profil", ft.Icons.PERSON_OUTLINE_ROUNDED, ft.Icons.PERSON_ROUNDED),
    ],
}

SCREEN_TITLES: dict[str, str] = {
    "ozet": "Genel Bakış",
    "daireler": "Daireler & Sakinler",
    "aidatlar": "Aidat & Borçlar",
    "odemeler": "Ödemeler & Makbuz",
    "makbuz_dogrulama": "QR Doğrulama",
    "finans": "Finansal Defter",
    "talepler": "Arıza & Talepler",
    "duyurular": "Site Duyuruları",
    "profil": "Profil & Ayarlar",
    "menu": "Yönetim Merkezi",
}


def get_tabs_for_role(role: str) -> list[NavTab]:
    return ROLE_TABS.get(role.upper(), ROLE_TABS["RESIDENT"])


def _is_tab_active(role: str, tab_key: str, active_screen: str) -> bool:
    if tab_key == active_screen:
        return True
    if role == "ADMIN" and tab_key == "menu" and active_screen in {
        "aidatlar",
        "talepler",
        "duyurular",
        "makbuz_dogrulama",
        "profil",
    }:
        return True
    if role == "RESIDENT" and tab_key == "aidatlar" and active_screen in {
        "odemeler",
        "makbuz_dogrulama",
    }:
        return True
    if role == "AUDITOR" and tab_key == "odemeler" and active_screen in {
        "aidatlar",
        "makbuz_dogrulama",
        "duyurular",
    }:
        return True
    return False


def build_floating_dock(
    role: str,
    active_screen: str,
    on_select_screen: callable,
) -> ft.Container:
    """Özel tasarım yüzen koyu kapsül alt navigasyon çubuğu."""
    tabs = get_tabs_for_role(role)
    buttons: list[ft.Control] = []

    for tab in tabs:
        active = _is_tab_active(role, tab.key, active_screen)
        buttons.append(
            ft.Container(
                width=48 if active else 44,
                height=42,
                border_radius=ft.BorderRadius.all(15),
                bgcolor=theme.PRIMARY if active else "transparent",
                alignment=ft.Alignment.CENTER,
                tooltip=tab.label,
                ink=True,
                on_click=lambda _e, dest=tab.key: on_select_screen(dest),
                content=ft.Icon(
                    tab.selected_icon if active else tab.icon,
                    size=21,
                    color=theme.NAVY_DEEP if active else theme.TEXT_MUTED,
                ),
            )
        )

    return ft.Container(
        margin=ft.Margin.only(left=14, right=14, bottom=12, top=4),
        padding=ft.Padding.symmetric(horizontal=10, vertical=7),
        bgcolor=theme.DOCK_BG,
        border=ft.Border.all(1, theme.BORDER_SUBTLE),
        border_radius=ft.BorderRadius.all(24),
        shadow=theme.DOCK_SHADOW,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_AROUND,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=buttons,
        ),
    )


def build_navigation_bar(
    role: str,
    active_screen: str,
    on_select_screen: callable,
) -> ft.Container:
    """Geriye dönük uyumluluk için özel yüzen dock bileşenini döndürür."""
    return build_floating_dock(role, active_screen, on_select_screen)
