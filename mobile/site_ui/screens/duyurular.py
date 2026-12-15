"""Site Duyuruları ekranı (Yönetici yayınlar; tüm roller okur — Geliştirici B)."""

from __future__ import annotations

from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import format_iso_date_tr


def build_duyurular_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "RESIDENT")).upper()

    body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)

    def _load() -> None:
        body.controls = [ui.loading_view("Duyurular yükleniyor...")]
        app.page.update()
        try:
            items = app.api.list_announcements()
            _render(items)
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _open_publish_dialog(_e: ft.ControlEvent) -> None:
        title_f = ft.TextField(label="Duyuru Başlığı", hint_text="Örn. Ocak Ayı Genel Kurul Toplantısı")
        content_f = ft.TextField(
            label="Duyuru İçeriği",
            hint_text="Tüm site sakinleriyle paylaşılacak metin...",
            multiline=True,
            min_lines=4,
        )
        pub_btn = ui.primary_button("Yayınla", icon=ft.Icons.CAMPAIGN, bgcolor=theme.SECONDARY)

        def _submit(_ev: ft.ControlEvent) -> None:
            if len((title_f.value or "").strip()) < 2 or len((content_f.value or "").strip()) < 2:
                ui.show_snack(app.page, "Başlık ve içerik en az 2 karakter olmalıdır.", kind="warning")
                return
            pub_btn.disabled = True
            app.page.update()
            try:
                app.api.create_announcement(title_f.value.strip(), content_f.value.strip())
                app.page.pop_dialog()
                ui.show_snack(app.page, "Yeni site duyurusu yayınlandı.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                pub_btn.disabled = False
                app.page.update()

        pub_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Yeni Duyuru Yayınla"),
            scrollable=True,
            content=ft.Column(tight=True, spacing=10, width=330, controls=[title_f, content_f]),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                pub_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _render(items: list[dict[str, Any]]) -> None:
        controls: list[ft.Control] = [
            ui.section_header(
                "Site Duyuruları",
                f"{len(items)} duyuru",
                action=ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda _e: _load()),
            )
        ]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        if role == "ADMIN":
            controls.append(
                ui.primary_button(
                    "Yeni Duyuru Yayınla",
                    icon=ft.Icons.CAMPAIGN,
                    bgcolor=theme.SECONDARY,
                    expand=True,
                    on_click=_open_publish_dialog,
                )
            )

        if not items:
            controls.append(ui.empty_view("Henüz duyuru yok", "Yönetim tarafından yayınlanan duyurular burada görünür."))
        else:
            for ann in items:
                controls.append(
                    ui.info_card(
                        ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    spacing=8,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Icon(ft.Icons.CAMPAIGN_OUTLINED, color=theme.SECONDARY, size=20),
                                        ft.Text(
                                            str(ann.get("title", "")),
                                            size=15,
                                            weight=ft.FontWeight.BOLD,
                                            color=theme.PRIMARY,
                                            expand=True,
                                        ),
                                    ],
                                ),
                                ft.Text(str(ann.get("content", "")), size=13, color=theme.TEXT_PRIMARY),
                                ft.Divider(height=1, color=theme.BORDER),
                                ft.Text(
                                    f"Yayınlayan: {ann.get('created_by_name', 'Site Yönetimi')} • {format_iso_date_tr(ann.get('created_at'))}",
                                    size=11,
                                    color=theme.TEXT_MUTED,
                                ),
                            ],
                        ),
                        padding=14,
                    )
                )

        body.controls = controls

    _load()
    return body
