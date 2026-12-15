"""Aidat ve Borçlar ekranı (Yönetici / Sakin / Denetçi — Geliştirici B)."""

from __future__ import annotations

from datetime import date
from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import (
    DUE_STATUS_LABELS,
    format_iso_date_tr,
    format_kurus_tl,
    format_period_tr,
    label_for,
    parse_tl_to_kurus,
)


def build_aidatlar_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "RESIDENT")).upper()

    body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
    period_filter = ft.TextField(
        label="Dönem (YYYY-MM)",
        hint_text="Örn. 2026-12",
        dense=True,
        expand=True,
    )

    def _load() -> None:
        body.controls = [ui.loading_view("Aidat ve borç kayıtları yükleniyor...")]
        app.page.update()
        try:
            p = (period_filter.value or "").strip() or None
            dues = app.api.list_dues(period=p)
            _render(dues)
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _open_batch_dialog(_e: ft.ControlEvent) -> None:
        today = date.today()
        period_f = ft.TextField(label="Dönem (YYYY-MM)", value=today.strftime("%Y-%m"))
        due_date_f = ft.TextField(label="Son Ödeme Tarihi (YYYY-MM-DD)", value=f"{today.strftime('%Y-%m')}-25")
        amount_f = ft.TextField(
            label="Daire Başı Aidat Tutarı (TL)",
            hint_text="Örn. 1500 veya 1500,50",
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        submit_btn = ui.primary_button("Toplu Aidat Oluştur", icon=ft.Icons.ADD_CARD, bgcolor=theme.SECONDARY)

        def _submit(_ev: ft.ControlEvent) -> None:
            try:
                kurus = parse_tl_to_kurus(amount_f.value or "")
            except ValueError as err:
                ui.show_snack(app.page, str(err), kind="warning")
                return

            submit_btn.disabled = True
            app.page.update()
            try:
                res = app.api.create_dues_batch(
                    (period_f.value or "").strip(),
                    (due_date_f.value or "").strip(),
                    kurus,
                )
                app.page.pop_dialog()
                ui.show_snack(
                    app.page,
                    f"{res['created_count']} daire için aidat oluşturuldu ({res['skipped_count']} mevcut kayıt atlandı).",
                    kind="success",
                )
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                submit_btn.disabled = False
                app.page.update()

        submit_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Toplu Aidat Tahakkuku"),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Text(
                        "Tüm aktif daireler için seçilen döneme tekil borç kaydı oluşturulur. Aynı dönem tekrarlanmaz.",
                        size=12,
                        color=theme.TEXT_MUTED,
                    ),
                    period_f,
                    due_date_f,
                    amount_f,
                ],
            ),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                submit_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _render(dues: list[dict[str, Any]]) -> None:
        title = "Borçlarım" if role == "RESIDENT" else "Aidat ve Borç Listesi"
        subtitle = (
            "Aktif dairenize ait tüm dönem borçları"
            if role == "RESIDENT"
            else ("Salt okunur denetim görünümü" if role == "AUDITOR" else "Tüm dairelerin tahakkuk ve tahsilat durumu")
        )

        controls: list[ft.Control] = [
            ui.section_header(
                title,
                subtitle,
                action=ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda _e: _load()),
            )
        ]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        if role == "ADMIN":
            controls.append(
                ui.primary_button(
                    "Toplu Aidat Oluştur",
                    icon=ft.Icons.ADD_CARD,
                    bgcolor=theme.SECONDARY,
                    expand=True,
                    on_click=_open_batch_dialog,
                )
            )

        controls.append(
            ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    period_filter,
                    ui.secondary_button("Filtrele", icon=ft.Icons.FILTER_LIST, on_click=lambda _e: _load()),
                ],
            )
        )

        if not dues:
            controls.append(ui.empty_view("Borç kaydı bulunamadı", "Seçilen kritere uygun aidat kaydı yok."))
        else:
            for due in dues:
                remaining = int(due.get("remaining_kurus", 0))
                status_code = str(due.get("status", "UNPAID"))
                card_controls: list[ft.Control] = [
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(
                                        f"{due.get('block_name')} — Daire {due.get('apartment_number')}",
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                        color=theme.PRIMARY,
                                    ),
                                    ft.Text(
                                        f"Dönem: {format_period_tr(due.get('period'))} ({due.get('period')}) • Vade: {format_iso_date_tr(due.get('due_date'))}",
                                        size=12,
                                        color=theme.TEXT_MUTED,
                                    ),
                                ],
                            ),
                            ui.status_badge(label_for(DUE_STATUS_LABELS, status_code), status_code),
                        ],
                    ),
                    ft.Divider(height=1, color=theme.BORDER),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Tahakkuk", size=11, color=theme.TEXT_MUTED),
                                    ft.Text(format_kurus_tl(due.get("amount_kurus")), size=13, weight=ft.FontWeight.W_600),
                                ],
                            ),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Ödenen", size=11, color=theme.TEXT_MUTED),
                                    ft.Text(format_kurus_tl(due.get("paid_kurus")), size=13, color=theme.SUCCESS_FG, weight=ft.FontWeight.W_600),
                                ],
                            ),
                            ft.Column(
                                spacing=2,
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                                controls=[
                                    ft.Text("Kalan", size=11, color=theme.TEXT_MUTED),
                                    ft.Text(
                                        format_kurus_tl(remaining),
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                        color=theme.DANGER_FG if remaining > 0 else theme.SUCCESS_FG,
                                    ),
                                ],
                            ),
                        ],
                    ),
                ]

                if role == "RESIDENT" and remaining > 0:
                    card_controls.append(
                        ui.primary_button(
                            "Ödeme Bildirimi Gönder",
                            icon=ft.Icons.SEND,
                            bgcolor=theme.SECONDARY,
                            expand=True,
                            on_click=lambda _e, d_id=int(due["id"]): app.navigate("odemeler", preselect_due_id=d_id),
                        )
                    )
                elif role == "ADMIN" and remaining > 0:
                    card_controls.append(
                        ui.secondary_button(
                            "Manuel Tahsilat Kaydet",
                            icon=ft.Icons.POINT_OF_SALE,
                            expand=True,
                            on_click=lambda _e, d_id=int(due["id"]): app.navigate("odemeler", preselect_due_id=d_id),
                        )
                    )

                controls.append(ui.info_card(ft.Column(spacing=8, controls=card_controls), padding=12))

        body.controls = controls

    _load()
    return body
