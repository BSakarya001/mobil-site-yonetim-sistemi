"""Profil, Hesap Bilgileri, Bağlantı Durumu ve Oturum Kapatma ekranı (Geliştirici B)."""

from __future__ import annotations

from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import RELATION_LABELS, ROLE_LABELS, label_for


def build_profil_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "RESIDENT")).upper()
    apartments = user.get("apartments") or []

    health_status = ft.Text(f"Bağlı API: {app.api.base_url}", size=12, color=theme.TEXT_MUTED)

    def _test_connection(_e: ft.ControlEvent) -> None:
        try:
            res = app.api.health()
            health_status.value = f"Sunucu aktif ({res.get('status', 'ok')}) — {app.api.base_url}"
            health_status.color = theme.SUCCESS_FG
            ui.show_snack(app.page, "Sunucu bağlantısı sağlıklı.", kind="success")
        except ApiError as exc:
            health_status.value = exc.message
            health_status.color = theme.DANGER_FG
            ui.show_snack(app.page, exc.message, kind="error")
        app.page.update()

    controls: list[ft.Control] = [
        ui.section_header("Profil ve Hesap Bilgileri"),
    ]
    if app.api.demo_mode:
        controls.append(ui.demo_banner())

    controls.append(
        ui.info_card(
            ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=48,
                                height=48,
                                border_radius=ft.BorderRadius.all(24),
                                bgcolor=theme.PRIMARY,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(ft.Icons.PERSON, color=theme.SURFACE, size=26),
                            ),
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(
                                        str(user.get("ad_soyad", "Kullanıcı")),
                                        size=16,
                                        weight=ft.FontWeight.BOLD,
                                        color=theme.PRIMARY,
                                    ),
                                    ft.Text(str(user.get("email", "")), size=12, color=theme.TEXT_MUTED),
                                ],
                            ),
                        ],
                    ),
                    ui.status_badge(label_for(ROLE_LABELS, role), "ACTIVE"),
                ],
            ),
            padding=16,
        )
    )

    if role == "RESIDENT":
        apt_items: list[ft.Control] = [
            ft.Text("Aktif Daire İlişkilerim", size=14, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
        ]
        if not apartments:
            apt_items.append(ft.Text("Aktif daire kaydınız bulunmuyor.", size=12, color=theme.TEXT_MUTED))
        else:
            for apt in apartments:
                apt_items.append(
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                f"{apt.get('block_name')} — Daire {apt.get('number')} (Kat {apt.get('floor')})",
                                size=13,
                                weight=ft.FontWeight.W_600,
                            ),
                            ui.status_badge(label_for(RELATION_LABELS, apt.get("relation_type")), "ACTIVE"),
                        ],
                    )
                )
        controls.append(ui.info_card(ft.Column(spacing=8, controls=apt_items), padding=14))

    controls.append(
        ui.info_card(
            ft.Column(
                spacing=8,
                controls=[
                    ft.Text("Hızlı Araçlar", size=14, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                    ft.Row(
                        controls=[
                            ui.secondary_button(
                                "Makbuz QR / Kod Doğrulama",
                                icon=ft.Icons.QR_CODE_2,
                                expand=True,
                                on_click=lambda _e: app.navigate("makbuz_dogrulama"),
                            ),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ui.secondary_button(
                                "Site Duyuruları",
                                icon=ft.Icons.CAMPAIGN_OUTLINED,
                                expand=True,
                                on_click=lambda _e: app.navigate("duyurular"),
                            ),
                        ]
                    ),
                ],
            ),
            padding=14,
        )
    )

    controls.append(
        ui.info_card(
            ft.Column(
                spacing=8,
                controls=[
                    ft.Text("Sunucu Bağlantısı ve Güvenlik", size=14, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                    health_status,
                    ft.Text(
                        "Oturum belirteci yalnızca uygulama belleğinde tutulur; uygulama kapandığında güvenlik amacıyla tekrar giriş istenir.",
                        size=11,
                        color=theme.TEXT_MUTED,
                    ),
                    ft.Row(
                        controls=[
                            ui.secondary_button(
                                "Sunucu Bağlantısını Test Et",
                                icon=ft.Icons.WIFI_TETHERING,
                                expand=True,
                                on_click=_test_connection,
                            ),
                        ]
                    ),
                ],
            ),
            padding=14,
        )
    )

    controls.append(
        ft.Row(
            controls=[
                ui.primary_button(
                    "Oturumu Kapat",
                    icon=ft.Icons.LOGOUT,
                    bgcolor="#B83842",
                    color="#FFFFFF",
                    expand=True,
                    on_click=lambda _e: app.logout(),
                ),
            ]
        )
    )

    return ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True, controls=controls)
