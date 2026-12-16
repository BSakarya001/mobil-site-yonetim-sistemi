"""Mobil Site Yönetim Sistemi — 2026 Özel Mobil Çerçeve ve Uygulama Denetleyicisi (Geliştirici B)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import flet as ft

from . import components as ui
from . import navigation
from . import theme
from .api_client import DEFAULT_API_BASE_URL, SiteApiClient
from .utils import load_saved_api_url, save_api_url
from .screens.aidatlar import build_aidatlar_screen
from .screens.daireler import build_daireler_screen
from .screens.duyurular import build_duyurular_screen
from .screens.finans import build_finans_screen
from .screens.giris import build_giris_screen
from .screens.makbuz_dogrulama import build_makbuz_dogrulama_screen
from .screens.odemeler import build_odemeler_screen
from .screens.ozet import build_ozet_screen
from .screens.profil import build_profil_screen
from .screens.talepler import build_talepler_screen

ASSETS_DIR = str(Path(__file__).resolve().parent.parent / "assets")


class SiteYonetimApp:
    """Tüm ekran geçişlerini, oturumu ve özel mobil çerçeveyi yönetir."""

    def __init__(self, page: ft.Page) -> None:
        self.page = page
        initial_url = load_saved_api_url() or os.getenv("SITE_API_URL") or DEFAULT_API_BASE_URL
        self.api = SiteApiClient(
            base_url=initial_url,
            demo_mode=False,
            on_unauthorized=self._handle_unauthorized,
        )
        self.active_screen: str = "giris"

        self.page.title = "Site Yönetim"
        self.page.fonts = {
            theme.FONT_DISPLAY: "https://fonts.gstatic.com/s/playfairdisplay/v37/nuFvD-vYSZviVYUb_rj3ij__anPXJzDwcbmjWBN2PKdFvUDQZNLo_U2r.ttf",
            theme.FONT_SANS: "https://fonts.gstatic.com/s/plusjakartasans/v8/LDIbaomQNQcsA88c7O9yZ4KMCoOg4IA6-91aHEjcWuA_qU79TR_V.ttf",
        }
        self.page.theme = theme.build_theme()
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.bgcolor = theme.FRAME_BACKDROP
        self.page.padding = ft.Padding.all(0)

        try:
            self.page.window.width = 412
            self.page.window.height = 860
            self.page.window.min_width = 360
            self.page.window.min_height = 640
        except Exception:
            pass

        self._header_slot = ft.Container()
        self._body_container = ft.Container(
            expand=True,
            bgcolor=theme.BACKGROUND,
            padding=ft.Padding.all(0),
        )
        self._dock_slot = ft.Container()

        is_mobile_os = getattr(self.page, "platform", None) in {
            ft.PagePlatform.ANDROID,
            ft.PagePlatform.IOS,
        }
        self._is_mobile_os = is_mobile_os

        app_stack = ft.Column(
            spacing=0,
            expand=True,
            controls=[
                self._header_slot,
                self._body_container,
                self._dock_slot,
            ],
        )

        if is_mobile_os:
            self.page.bgcolor = theme.BACKGROUND
            self.page.add(ft.SafeArea(expand=True, content=app_stack))
        else:
            phone_shell = ft.Container(
                width=412,
                expand=True,
                bgcolor=theme.BACKGROUND,
                border=ft.Border.all(1.5, "#343B40"),
                border_radius=ft.BorderRadius.all(34),
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                shadow=[
                    ft.BoxShadow(
                        blur_radius=40,
                        spread_radius=4,
                        color="#8C000000",
                        offset=ft.Offset(0, 14),
                    )
                ],
                content=app_stack,
            )
            self.page.add(
                ft.Container(
                    expand=True,
                    bgcolor=theme.FRAME_BACKDROP,
                    padding=ft.Padding.symmetric(vertical=14, horizontal=10),
                    alignment=ft.Alignment.CENTER,
                    content=phone_shell,
                )
            )

    def register_service(self, service: Any) -> None:
        """Flet 1.x servislerini (FilePicker, Share vb.) güvenli biçimde kaydeder."""
        if service not in self.page.services:
            self.page.services.append(service)

    def save_api_base_url(self, raw_url: str) -> tuple[bool, str]:
        """API sunucu adresini doğrular, cihaza kalıcı kaydeder ve aktif istemciye uygular."""
        saved_ok, normalized = save_api_url(raw_url)
        self.api.set_base_url(normalized)
        return saved_ok, normalized

    def _handle_unauthorized(self) -> None:
        self.show_login()
        ui.show_snack(
            self.page,
            "Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.",
            kind="warning",
        )

    def _circle_icon_btn(
        self,
        icon: ft.IconData,
        tooltip: str,
        on_click: callable,
        *,
        icon_color: str = theme.PRIMARY,
    ) -> ft.Container:
        return ft.Container(
            width=38,
            height=38,
            border_radius=ft.BorderRadius.all(19),
            bgcolor=theme.SURFACE,
            border=ft.Border.all(1, theme.BORDER),
            alignment=ft.Alignment.CENTER,
            tooltip=tooltip,
            ink=True,
            on_click=on_click,
            content=ft.Icon(icon, size=18, color=icon_color),
        )

    def _set_chrome(
        self,
        *,
        header_title: str | None = None,
        show_back_to_home: bool = False,
        role: str | None = None,
        active_screen: str = "ozet",
        full_bleed: bool = False,
    ) -> None:
        # Varsayılan Material AppBar ve NavigationBar hiç kullanılmaz
        self.page.appbar = None
        self.page.navigation_bar = None

        if full_bleed:
            self._body_container.padding = ft.Padding.all(0)
        else:
            self._body_container.padding = ft.Padding.only(left=16, right=16, top=12, bottom=4)

        if header_title:
            left_ctrl: list[ft.Control] = []
            if show_back_to_home:
                left_ctrl.append(
                    self._circle_icon_btn(
                        ft.Icons.ARROW_BACK_IOS_NEW_ROUNDED,
                        "Geri",
                        lambda _e: self.navigate("ozet") if self.api.is_authenticated else self.show_login(),
                    )
                )
            self._header_slot.content = ft.Container(
                padding=ft.Padding.only(left=16, right=16, top=14, bottom=8),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row(
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            expand=True,
                            controls=[
                                *left_ctrl,
                                ft.Text(
                                    header_title,
                                    size=21,
                                    font_family=theme.FONT_DISPLAY,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.PRIMARY,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                    expand=True,
                                ),
                            ],
                        ),
                        *(
                            [
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        self._circle_icon_btn(
                                            ft.Icons.QR_CODE_2,
                                            "Makbuz Doğrula",
                                            lambda _e: self.navigate("makbuz_dogrulama"),
                                            icon_color=theme.ICE_TURQUOISE,
                                        ),
                                        self._circle_icon_btn(
                                            ft.Icons.LOGOUT_ROUNDED,
                                            "Çıkış Yap",
                                            lambda _e: self.logout(),
                                            icon_color=theme.TEXT_SECONDARY,
                                        ),
                                    ],
                                )
                            ]
                            if self.api.is_authenticated
                            else []
                        ),
                    ],
                ),
            )
        else:
            self._header_slot.content = None

        if role:
            self._dock_slot.content = navigation.build_floating_dock(
                role=role,
                active_screen=active_screen,
                on_select_screen=self.navigate,
            )
        else:
            self._dock_slot.content = None

    def show_login(self) -> None:
        self.active_screen = "giris"
        self._set_chrome(header_title=None, role=None, full_bleed=True)
        self._body_container.content = build_giris_screen(self)
        self.page.update()

    def open_public_verify(self) -> None:
        self.active_screen = "makbuz_dogrulama"
        self._set_chrome(
            header_title="QR Doğrulama",
            show_back_to_home=True,
            role=None,
            full_bleed=False,
        )
        self._body_container.content = build_makbuz_dogrulama_screen(self, is_public_mode=True)
        self.page.update()

    def on_login_success(self) -> None:
        user = self.api.current_user or {}
        ui.show_snack(
            self.page,
            f"Hoş geldiniz, {user.get('ad_soyad', '')}",
            kind="success",
        )
        self.navigate("ozet")

    def logout(self) -> None:
        self.api.logout()
        self.show_login()
        ui.show_snack(self.page, "Oturum güvenli şekilde kapatıldı.", kind="info")

    def _build_admin_menu_screen(self) -> ft.Control:
        items = [
            ("Aidat & Tahakkuk", "Toplu dönem oluşturma ve borç listesi", ft.Icons.RECEIPT_LONG_OUTLINED, "aidatlar"),
            ("Ödemeler & Makbuz", "Bildirim onay/red, manuel tahsilat ve PDF", ft.Icons.PAYMENTS_OUTLINED, "odemeler"),
            ("QR Makbuz Doğrulama", "Belge geçerliliği ve seri numarası sorgusu", ft.Icons.QR_CODE_2, "makbuz_dogrulama"),
            ("Arıza & Talepler", "Sakin taleplerini yönet ve yanıtla", ft.Icons.BUILD_OUTLINED, "talepler"),
            ("Site Duyuruları", "Yeni duyuru yayınla ve arşivi gör", ft.Icons.CAMPAIGN_OUTLINED, "duyurular"),
            ("Profil & Çıkış", "Hesap bilgileri ve sunucu testi", ft.Icons.PERSON_OUTLINE_ROUNDED, "profil"),
        ]
        cards: list[ft.Control] = []
        if self.api.demo_mode:
            cards.append(ui.demo_banner())

        for title, subtitle, icon, target in items:
            cards.append(
                ft.Container(
                    bgcolor=theme.SURFACE,
                    border=ft.Border.all(1, theme.BORDER),
                    border_radius=ft.BorderRadius.all(20),
                    padding=ft.Padding.symmetric(horizontal=15, vertical=14),
                    shadow=theme.CARD_SHADOW,
                    ink=True,
                    on_click=lambda _e, dest=target: self.navigate(dest),
                    content=ft.Row(
                        spacing=13,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=40,
                                height=40,
                                border_radius=ft.BorderRadius.all(13),
                                bgcolor=theme.SURFACE_ALT,
                                border=ft.Border.all(1, theme.BORDER_SUBTLE),
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(icon, color=theme.ICE_TURQUOISE, size=19),
                            ),
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(title, size=14, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
                                    ft.Text(subtitle, size=11.5, color=theme.TEXT_MUTED),
                                ],
                            ),
                            ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=19, color=theme.TEXT_MUTED),
                        ],
                    ),
                )
            )
        return ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True, controls=cards)

    def navigate(self, screen_key: str, **kwargs: Any) -> None:
        if not self.api.is_authenticated:
            self.show_login()
            return

        user = self.api.current_user or {}
        role = str(user.get("role", "RESIDENT")).upper()
        self.active_screen = screen_key

        # Ana sayfada (ozet) kendi özel editoryal başlığı olduğu için ayrı üst bar eklenmez
        if screen_key == "ozet":
            self._set_chrome(header_title=None, role=role, active_screen="ozet", full_bleed=False)
        else:
            title = navigation.SCREEN_TITLES.get(screen_key, "Site Yönetim")
            if self.api.demo_mode:
                title = f"{title} [DEMO]"
            self._set_chrome(
                header_title=title,
                show_back_to_home=False,
                role=role,
                active_screen=screen_key,
                full_bleed=False,
            )

        if screen_key == "ozet":
            content = build_ozet_screen(self)
        elif screen_key == "daireler":
            content = build_daireler_screen(self)
        elif screen_key == "aidatlar":
            content = build_aidatlar_screen(self)
        elif screen_key == "odemeler":
            content = build_odemeler_screen(self, preselect_due_id=kwargs.get("preselect_due_id"))
        elif screen_key == "makbuz_dogrulama":
            content = build_makbuz_dogrulama_screen(self, prefill_token=kwargs.get("prefill_token"))
        elif screen_key == "finans":
            content = build_finans_screen(self)
        elif screen_key == "talepler":
            content = build_talepler_screen(self)
        elif screen_key == "duyurular":
            content = build_duyurular_screen(self)
        elif screen_key == "profil":
            content = build_profil_screen(self)
        elif screen_key == "menu":
            content = self._build_admin_menu_screen()
        else:
            content = build_ozet_screen(self)

        self._body_container.content = content
        self.page.update()


def main(page: ft.Page) -> None:
    app = SiteYonetimApp(page)
    app.show_login()


def run() -> None:
    """Flet uygulamasını assets klasörüyle birlikte başlatır."""
    ft.run(main, assets_dir=ASSETS_DIR)
