"""Gelir-Gider ve Finans Özeti ekranı (Yönetici + Salt Okunur Denetçi — Geliştirici B)."""

from __future__ import annotations

from datetime import date
from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import (
    DIRECTION_LABELS,
    format_iso_date_tr,
    format_kurus_tl,
    label_for,
    parse_tl_to_kurus,
)


def build_finans_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "")).upper()
    if role not in {"ADMIN", "AUDITOR"}:
        return ui.empty_view(
            "Yetkisiz Ekran",
            "Site gelir-gider defteri yalnızca Yönetici ve Denetçi tarafından görüntülenebilir.",
            icon=ft.Icons.LOCK_OUTLINE,
        )

    body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
    dir_filter = ft.Dropdown(
        label="Tür",
        value="ALL",
        dense=True,
        expand=True,
        options=[
            ft.DropdownOption(key="ALL", text="Tümü"),
            ft.DropdownOption(key="INCOME", text="Gelirler"),
            ft.DropdownOption(key="EXPENSE", text="Giderler"),
        ],
    )
    cat_filter = ft.TextField(label="Kategori", hint_text="Örn. Enerji", dense=True, expand=True)

    def _load() -> None:
        body.controls = [ui.loading_view("Finansal veriler yükleniyor...")]
        app.page.update()
        try:
            direction = None if dir_filter.value in (None, "", "ALL") else str(dir_filter.value)
            category = (cat_filter.value or "").strip() or None
            summary = app.api.get_finance_summary()
            transactions = app.api.list_transactions(direction=direction, category=category)
            _render(summary, transactions)
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _open_new_tx_dialog(_e: ft.ControlEvent) -> None:
        dir_dd = ft.Dropdown(
            label="Hareket Türü",
            value="EXPENSE",
            options=[
                ft.DropdownOption(key="EXPENSE", text="Gider (EXPENSE)"),
                ft.DropdownOption(key="INCOME", text="Gelir (INCOME)"),
            ],
        )
        cat_f = ft.TextField(label="Kategori", hint_text="Örn. Enerji, Personel, Bakım-Onarım")
        amount_f = ft.TextField(label="Tutar (TL)", hint_text="Örn. 1250,50", keyboard_type=ft.KeyboardType.NUMBER)
        date_f = ft.TextField(label="İşlem Tarihi (YYYY-MM-DD)", value=date.today().isoformat())
        desc_f = ft.TextField(label="Açıklama", hint_text="Örn. Ortak alan elektrik faturası", multiline=True, min_lines=2)
        save_btn = ui.primary_button("Kaydet", icon=ft.Icons.SAVE, bgcolor=theme.SECONDARY)

        def _submit(_ev: ft.ControlEvent) -> None:
            try:
                kurus = parse_tl_to_kurus(amount_f.value or "")
            except ValueError as err:
                ui.show_snack(app.page, str(err), kind="warning")
                return
            if len((cat_f.value or "").strip()) < 2 or len((desc_f.value or "").strip()) < 2:
                ui.show_snack(app.page, "Kategori ve açıklama en az 2 karakter olmalıdır.", kind="warning")
                return

            save_btn.disabled = True
            app.page.update()
            try:
                app.api.create_transaction(
                    str(dir_dd.value or "EXPENSE"),
                    cat_f.value.strip(),
                    kurus,
                    (date_f.value or date.today().isoformat()).strip(),
                    desc_f.value.strip(),
                )
                app.page.pop_dialog()
                ui.show_snack(app.page, "Finansal hareket kaydedildi.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Yeni Gelir / Gider Kaydı"),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=10,
                width=330,
                controls=[
                    ft.Text(
                        "Aidat tahsilatları ödeme onayında otomatik gelir olarak kaydedilir; buradan yalnızca manuel gelir/gider girin.",
                        size=12,
                        color=theme.TEXT_MUTED,
                    ),
                    dir_dd,
                    cat_f,
                    amount_f,
                    date_f,
                    desc_f,
                ],
            ),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                save_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _render(summary: dict[str, Any], transactions: list[dict[str, Any]]) -> None:
        controls: list[ft.Control] = [
            ui.section_header(
                "Gelir-Gider Defteri",
                "Salt okunur denetim modu" if role == "AUDITOR" else "Kasa bakiyesi ve finansal hareketler",
                action=ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda _e: _load()),
            )
        ]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        controls.extend(
            [
                ft.Row(
                    spacing=8,
                    controls=[
                        ui.metric_card(
                            "Toplam Gelir",
                            format_kurus_tl(summary.get("total_income_kurus")),
                            icon=ft.Icons.TRENDING_UP,
                            accent=theme.SUCCESS_FG,
                        ),
                        ui.metric_card(
                            "Toplam Gider",
                            format_kurus_tl(summary.get("total_expense_kurus")),
                            icon=ft.Icons.TRENDING_DOWN,
                            accent=theme.DANGER_FG,
                        ),
                    ],
                ),
                ft.Row(
                    spacing=8,
                    controls=[
                        ui.metric_card(
                            "Net Kasa",
                            format_kurus_tl(summary.get("net_cash_kurus")),
                            icon=ft.Icons.ACCOUNT_BALANCE,
                            accent=theme.PRIMARY,
                        ),
                        ui.metric_card(
                            "Tahsilat Oranı",
                            str(summary.get("collection_rate_display", "N/A")),
                            icon=ft.Icons.PERCENT,
                            accent=theme.SECONDARY,
                        ),
                    ],
                ),
            ]
        )

        if role == "ADMIN":
            controls.append(
                ui.primary_button(
                    "Yeni Gelir / Gider Ekle",
                    icon=ft.Icons.ADD_CIRCLE_OUTLINE,
                    bgcolor=theme.SECONDARY,
                    expand=True,
                    on_click=_open_new_tx_dialog,
                )
            )

        controls.append(
            ui.info_card(
                ft.Column(
                    spacing=8,
                    controls=[
                        ft.Row(spacing=8, controls=[dir_filter, cat_filter]),
                        ui.secondary_button(
                            "Filtreyi Uygula",
                            icon=ft.Icons.FILTER_ALT_OUTLINED,
                            expand=True,
                            on_click=lambda _e: _load(),
                        ),
                    ],
                ),
                padding=10,
            )
        )

        monthly = summary.get("monthly_comparison") or []
        if monthly:
            controls.append(ui.section_header("Aylık Karşılaştırma"))
            for m in monthly[-6:]:
                net_m = int(m.get("net_kurus", 0))
                controls.append(
                    ui.info_card(
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(str(m.get("month")), size=13, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                                ft.Text(
                                    f"+{format_kurus_tl(m.get('income_kurus'))} / -{format_kurus_tl(m.get('expense_kurus'))}",
                                    size=11,
                                    color=theme.TEXT_MUTED,
                                ),
                                ft.Text(
                                    format_kurus_tl(net_m),
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=theme.SUCCESS_FG if net_m >= 0 else theme.DANGER_FG,
                                ),
                            ],
                        ),
                        padding=10,
                    )
                )

        controls.append(ui.section_header("Finansal Hareketler", f"{len(transactions)} kayıt"))
        if not transactions:
            controls.append(ui.empty_view("Hareket bulunamadı", "Seçilen filtrelere uygun gelir veya gider kaydı yok."))
        else:
            for tx in transactions:
                d_code = str(tx.get("direction", "EXPENSE"))
                is_inc = d_code == "INCOME"
                controls.append(
                    ui.info_card(
                        ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ui.status_badge(label_for(DIRECTION_LABELS, d_code), d_code),
                                        ft.Text(
                                            f"{'+' if is_inc else '-'}{format_kurus_tl(tx.get('amount_kurus'))}",
                                            size=15,
                                            weight=ft.FontWeight.BOLD,
                                            color=theme.SUCCESS_FG if is_inc else theme.DANGER_FG,
                                        ),
                                    ],
                                ),
                                ft.Text(
                                    f"{tx.get('category')} — {tx.get('description')}",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    f"İşlem Tarihi: {format_iso_date_tr(tx.get('transaction_date'))}"
                                    + (" • Otomatik aidat geliri" if tx.get("payment_id") else " • Manuel kayıt"),
                                    size=11,
                                    color=theme.TEXT_MUTED,
                                ),
                            ],
                        ),
                        padding=12,
                    )
                )

        body.controls = controls

    _load()
    return body
