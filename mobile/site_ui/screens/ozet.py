"""2026 Mimari Arduvaz-Lacivert & Buz-Turkuaz Ana Sayfa Ekranı (Geliştirici B).

Yönetici Ana Sayfası konsepti:
1. Kesintisiz üst profil satırı (avatar + ad/rol + dairesel buzlu QR ve yenileme butonları)
2. Ana finansal hero kartı: Net Kasa Bakiyesi + doğrudan kart içine entegre ışıklı
   buz-turkuaz yuvarlatılmış aylık sütun grafiği (gerçek `/reports/summary` verisi)
3. 2×2 kompakt buzlu bento KPI karoları (Tahsilat Oranı, Bekleyen Onay, Kalan Borç, Gider)
4. Işıklı buz-turkuaz "Hızlı İşlemler" öne çıkan aksiyon kartı
5. Editoryal aktivite akışı biçiminde Son Duyurular

Aynı tasarım dili Site Sakini ve Denetçi rollerine de rol ihtiyaçlarına göre uyarlanmıştır.
"""

from __future__ import annotations

from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import ROLE_LABELS, format_kurus_tl, label_for


def build_ozet_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "RESIDENT")).upper()

    body = ft.Column(spacing=13, scroll=ft.ScrollMode.HIDDEN, expand=True)

    def _load() -> None:
        body.controls = [ui.loading_view("Gerçek sunucu verileri yükleniyor...")]
        app.page.update()

        try:
            announcements = app.api.list_announcements()
            if role in {"ADMIN", "AUDITOR"}:
                summary = app.api.get_finance_summary()
                _render_admin_or_auditor(summary, announcements)
            else:
                my_summary = app.api.get_my_summary()
                _render_resident(my_summary, announcements)
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _profile_header(role_caption: str) -> ft.Control:
        full_name = str(user.get("ad_soyad") or "Kullanıcı")
        return ft.Container(
            padding=ft.Padding.only(top=10, bottom=2),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=11,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        expand=True,
                        controls=[
                            ft.Container(
                                width=44,
                                height=44,
                                border_radius=ft.BorderRadius.all(22),
                                bgcolor=theme.SURFACE_ELEVATED,
                                border=ft.Border.all(1.5, theme.ICE_TURQUOISE_DARK),
                                alignment=ft.Alignment.CENTER,
                                ink=True,
                                on_click=lambda _e: app.navigate("profil"),
                                content=ft.Text(
                                    ui.initials_of(full_name),
                                    size=14,
                                    weight=ft.FontWeight.W_700,
                                    color=theme.ICE_TURQUOISE_LIGHT,
                                ),
                            ),
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    ft.Text(
                                        full_name,
                                        size=15.5,
                                        weight=ft.FontWeight.W_700,
                                        color=theme.PRIMARY,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.Text(
                                        role_caption,
                                        size=11.5,
                                        color=theme.TEXT_MUTED,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(
                                width=40,
                                height=40,
                                border_radius=ft.BorderRadius.all(20),
                                bgcolor=theme.SURFACE,
                                border=ft.Border.all(1, theme.BORDER),
                                alignment=ft.Alignment.CENTER,
                                tooltip="QR Makbuz Doğrula",
                                ink=True,
                                on_click=lambda _e: app.navigate("makbuz_dogrulama"),
                                content=ft.Icon(ft.Icons.QR_CODE_2, size=19, color=theme.ICE_TURQUOISE),
                            ),
                            ft.Container(
                                width=40,
                                height=40,
                                border_radius=ft.BorderRadius.all(20),
                                bgcolor=theme.SURFACE,
                                border=ft.Border.all(1, theme.BORDER),
                                alignment=ft.Alignment.CENTER,
                                tooltip="Verileri Yenile",
                                ink=True,
                                on_click=lambda _e: _load(),
                                content=ft.Icon(ft.Icons.REFRESH_ROUNDED, size=19, color=theme.PRIMARY),
                            ),
                        ],
                    ),
                ],
            ),
        )

    def _announcements_section(announcements: list[dict[str, Any]]) -> ft.Control:
        items: list[ft.Control] = [
            ui.section_header(
                "Son Duyurular",
                action=ft.TextButton(
                    content="Tümü →",
                    on_click=lambda _e: app.navigate("duyurular"),
                    style=ft.ButtonStyle(color=theme.ICE_TURQUOISE),
                ),
            )
        ]
        if not announcements:
            items.append(
                ui.empty_view(
                    "Henüz duyuru yok",
                    "Yayınlanan site duyuruları burada listelenir.",
                    icon=ft.Icons.CAMPAIGN_OUTLINED,
                )
            )
        else:
            for ann in announcements[:3]:
                items.append(
                    ui.activity_announcement_card(
                        ann,
                        on_click=lambda _e: app.navigate("duyurular"),
                    )
                )
        return ft.Column(spacing=9, controls=items)

    def _render_admin_or_auditor(
        summary: dict[str, Any], announcements: list[dict[str, Any]]
    ) -> None:
        net_cash = int(summary.get("net_cash_kurus", 0))
        income_k = int(summary.get("total_income_kurus", 0))
        expense_k = int(summary.get("total_expense_kurus", 0))
        collected_k = int(summary.get("collected_dues_kurus", 0))
        rem_debt_k = int(summary.get("remaining_debt_kurus", 0))
        rate_disp = str(summary.get("collection_rate_display", "N/A"))
        rate_raw = summary.get("collection_rate_percent")
        pending_cnt = int(summary.get("pending_payment_requests_count", 0))
        monthly = list(summary.get("monthly_comparison") or [])

        try:
            rate_ratio = max(0.0, min(1.0, float(rate_raw) / 100.0)) if rate_raw is not None else 0.0
        except (TypeError, ValueError):
            rate_ratio = 0.0

        is_admin = role == "ADMIN"

        # 1. Ana Finansal Hero Kartı (Net Kasa + Kart İçi Entegre Buz-Turkuaz Sütun Grafiği)
        hero = ui.hero_chart_card(
            eyebrow="Net Kasa Bakiyesi",
            main_value=format_kurus_tl(net_cash),
            inline_caption=(
                f"Son {min(len(monthly), 6)} ay defter akışı"
                if monthly
                else "Onaylı kasa özeti"
            ),
            monthly_items=monthly,
            fallback_income_kurus=income_k,
            fallback_expense_kurus=expense_k,
            on_action_click=lambda _e: app.navigate("finans"),
            action_icon=ft.Icons.CALENDAR_MONTH_OUTLINED,
            action_tooltip="Gelir-Gider Defteri",
        )

        # 2. 2×2 Kompakt Editoryal Bento KPI Karoları
        bento_grid = ft.Column(
            spacing=10,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ui.bento_kpi_tile(
                            label="Tahsilat Oranı",
                            value=rate_disp,
                            sub_text=f"{format_kurus_tl(collected_k)} tahsil",
                            sub_color=theme.SUCCESS_FG,
                            progress=rate_ratio,
                            on_click=lambda _e: app.navigate("aidatlar"),
                        ),
                        ui.bento_kpi_tile(
                            label="Bekleyen Onay" if is_admin else "Toplam Gelir",
                            value=str(pending_cnt) if is_admin else format_kurus_tl(income_k),
                            sub_text=(
                                "Ödeme bildirimi"
                                if is_admin
                                else "Defter geliri"
                            ),
                            sub_color=(
                                theme.WARNING_FG
                                if (is_admin and pending_cnt > 0)
                                else theme.SUCCESS_FG
                            ),
                            on_click=lambda _e: app.navigate("odemeler" if is_admin else "finans"),
                        ),
                    ],
                ),
                ft.Row(
                    spacing=10,
                    controls=[
                        ui.bento_kpi_tile(
                            label="Kalan Borç",
                            value=format_kurus_tl(rem_debt_k),
                            sub_text="Açık aidat bakiyesi",
                            sub_color=theme.DANGER_FG if rem_debt_k > 0 else theme.SUCCESS_FG,
                            on_click=lambda _e: app.navigate("aidatlar"),
                        ),
                        ui.bento_kpi_tile(
                            label="Toplam Gider",
                            value=format_kurus_tl(expense_k),
                            sub_text="Onaylı defter gideri",
                            sub_color=theme.TEXT_SECONDARY,
                            on_click=lambda _e: app.navigate("finans"),
                        ),
                    ],
                ),
            ],
        )

        # 3. Işıklı Buz-Turkuaz Öne Çıkan Hızlı İşlemler Kartı
        if is_admin:
            quick_card = ui.ice_quick_actions_card(
                title="Hızlı İşlemler",
                subtitle="Aidat, onay, talep ve site duyurularını tek dokunuşla yönetin.",
                actions=[
                    ("Aidatlar", ft.Icons.RECEIPT_LONG_OUTLINED, lambda _e: app.navigate("aidatlar"), None),
                    ("Ödemeler", ft.Icons.PAYMENTS_OUTLINED, lambda _e: app.navigate("odemeler"), pending_cnt),
                    ("Talepler", ft.Icons.BUILD_OUTLINED, lambda _e: app.navigate("talepler"), None),
                    ("Duyuru", ft.Icons.CAMPAIGN_OUTLINED, lambda _e: app.navigate("duyurular"), None),
                ],
            )
        else:
            quick_card = ui.ice_quick_actions_card(
                title="Denetim Araçları",
                subtitle="Salt okunur finans, borç listesi ve QR makbuz doğrulama.",
                actions=[
                    ("Borçlar", ft.Icons.LIST_ALT_ROUNDED, lambda _e: app.navigate("aidatlar"), None),
                    ("Tahsilat", ft.Icons.RECEIPT_OUTLINED, lambda _e: app.navigate("odemeler"), None),
                    ("QR Sorgu", ft.Icons.QR_CODE_2, lambda _e: app.navigate("makbuz_dogrulama"), None),
                    ("Duyuru", ft.Icons.CAMPAIGN_OUTLINED, lambda _e: app.navigate("duyurular"), None),
                ],
            )

        controls: list[ft.Control] = [_profile_header(label_for(ROLE_LABELS, role))]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        controls.extend(
            [
                hero,
                bento_grid,
                quick_card,
                _announcements_section(announcements),
                ft.Container(height=6),
            ]
        )
        body.controls = controls

    def _render_resident(
        my_summary: dict[str, Any], announcements: list[dict[str, Any]]
    ) -> None:
        total_dues = int(my_summary.get("total_dues_kurus", 0))
        paid = int(my_summary.get("total_paid_kurus", 0))
        rem = int(my_summary.get("total_remaining_kurus", 0))
        overdue = int(my_summary.get("overdue_count", 0))
        pending = int(my_summary.get("pending_requests_count", 0))
        apartments = my_summary.get("apartments") or []

        apt_caption = (
            f"{apartments[0]['block_name']} • Daire {apartments[0]['number']}"
            if apartments
            else label_for(ROLE_LABELS, role)
        )
        paid_ratio = (paid / total_dues) if total_dues > 0 else 1.0

        hero = ui.hero_chart_card(
            eyebrow="Güncel Kalan Borcum",
            main_value=format_kurus_tl(rem),
            inline_caption="Borç kapalı" if rem == 0 else f"{format_kurus_tl(paid)} ödendi",
            monthly_items=[],
            fallback_income_kurus=paid,
            fallback_expense_kurus=rem,
            left_label="Ödenen",
            right_label="Kalan",
            on_action_click=lambda _e: app.navigate("aidatlar"),
            action_icon=ft.Icons.RECEIPT_LONG_OUTLINED,
            action_tooltip="Borçlarım",
        )

        bento_grid = ft.Row(
            spacing=10,
            controls=[
                ui.bento_kpi_tile(
                    label="Vadesi Geçen",
                    value=str(overdue),
                    sub_text="Gecikmiş dönem",
                    sub_color=theme.DANGER_FG if overdue > 0 else theme.SUCCESS_FG,
                    progress=paid_ratio,
                    on_click=lambda _e: app.navigate("aidatlar"),
                ),
                ui.bento_kpi_tile(
                    label="Bekleyen Bildirim",
                    value=str(pending),
                    sub_text="Yönetici onayında",
                    sub_color=theme.WARNING_FG if pending > 0 else theme.TEXT_MUTED,
                    on_click=lambda _e: app.navigate("odemeler"),
                ),
            ],
        )

        quick_card = ui.ice_quick_actions_card(
            title="Hızlı İşlemler",
            subtitle="Ödeme bildirimi, makbuz PDF'i ve arıza talebi oluşturun.",
            actions=[
                ("Ödeme", ft.Icons.UPLOAD_FILE_OUTLINED, lambda _e: app.navigate("odemeler"), None),
                ("Borçlar", ft.Icons.RECEIPT_LONG_OUTLINED, lambda _e: app.navigate("aidatlar"), None),
                ("Talep Aç", ft.Icons.BUILD_OUTLINED, lambda _e: app.navigate("talepler"), None),
                ("QR Sorgu", ft.Icons.QR_CODE_2, lambda _e: app.navigate("makbuz_dogrulama"), None),
            ],
        )

        controls: list[ft.Control] = [_profile_header(apt_caption)]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        controls.extend(
            [
                hero,
                bento_grid,
                quick_card,
                _announcements_section(announcements),
                ft.Container(height=6),
            ]
        )
        body.controls = controls

    _load()
    return body
