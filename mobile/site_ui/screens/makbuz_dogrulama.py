"""Zorunlu P0 Makbuz QR / Kod Doğrulama ekranı (Geliştirici B).

Ana teknik şartname Bölüm 7.2 kuralları:
- Fiziksel Android telefonun yerleşik kamerası / QR okuyucusu PDF üzerindeki QR'ı
  okuduğunda merkezi sunucudaki `/verify/receipts/{token}` sayfasını açar.
- Aynı telefondaki PDF için alternatif olarak bu ekranda doğrulama kodu veya
  bağlantı yapıştırılarak `GET /api/v1/receipts/verify/{token}` sorgulanır.
- Geçerli belge: yalnız geçerlilik durumu + belge seri numarası (`receipt_no`) gösterilir;
  kişisel veri, tutar veya PDF açığa çıkarılmaz.
- Geçersiz / geri çekilmiş belge: başarı gösterilmez.
- Ağ kesintisi / zaman aşımı: "Doğrulanamadı — tekrar deneyin" gösterilir
  (geçersiz belge olarak işaretlenmez!).
"""

from __future__ import annotations

from typing import Any

import flet as ft

from .. import components as ui
from .. import theme


def build_makbuz_dogrulama_screen(
    app: Any,
    prefill_token: str | None = None,
    *,
    is_public_mode: bool = False,
) -> ft.Control:
    token_field = ft.TextField(
        label="Doğrulama Kodu veya QR Bağlantısı",
        value=prefill_token or "",
        hint_text="PDF altındaki kodu veya /verify/receipts/... adresini yapıştırın",
        prefix_icon=ft.Icons.QR_CODE_SCANNER,
        multiline=False,
        border_radius=10,
    )
    result_slot = ft.Column(spacing=8)
    query_btn = ui.primary_button(
        "Makbuzu Doğrula",
        icon=ft.Icons.VERIFIED_USER,
        bgcolor=theme.SECONDARY,
        expand=True,
    )

    def _run_verify(_e: ft.ControlEvent | None = None) -> None:
        raw = (token_field.value or "").strip()
        if not raw:
            ui.show_snack(app.page, "Lütfen doğrulama kodunu girin.", kind="warning")
            return

        query_btn.disabled = True
        result_slot.controls = [ui.loading_view("Merkezi sunucuda belge sorgulanıyor...")]
        app.page.update()

        try:
            res = app.api.verify_receipt_token(raw)
            state = res.get("state")

            if state == "VALID":
                receipt_no = res.get("receipt_no", "—")
                result_slot.controls = [
                    ui.info_card(
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.VERIFIED, size=44, color=theme.SUCCESS_FG),
                                ui.status_badge("GEÇERLİ BELGE", "VALID"),
                                ft.Text(
                                    f"Belge Seri No: {receipt_no}",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                    color=theme.SUCCESS_FG,
                                ),
                                ft.Text(
                                    "Bu tahsilat makbuzu merkezi sistemde kayıtlı ve geçerlidir. "
                                    "Gizlilik gereği kişisel veya finansal detay gösterilmez.",
                                    size=12,
                                    color=theme.TEXT_PRIMARY,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                        ),
                        padding=18,
                        bgcolor=theme.SUCCESS_BG,
                        border_color=theme.SUCCESS_FG,
                    )
                ]
            elif state == "NETWORK_ERROR":
                result_slot.controls = [
                    ui.info_card(
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.WIFI_OFF_OUTLINED, size=42, color=theme.WARNING_FG),
                                ui.status_badge("Doğrulanamadı — tekrar deneyin", "NETWORK_ERROR"),
                                ft.Text(
                                    res.get("message") or "Doğrulanamadı — tekrar deneyin.",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.WARNING_FG,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    "Bağlantı sorunu nedeniyle sunucuya ulaşılamadı. Bu sonuç belgenin geçersiz olduğu anlamına gelmez.",
                                    size=12,
                                    color=theme.TEXT_PRIMARY,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ui.secondary_button(
                                    "Tekrar Dene",
                                    icon=ft.Icons.REFRESH,
                                    on_click=_run_verify,
                                ),
                            ],
                        ),
                        padding=18,
                        bgcolor=theme.WARNING_BG,
                        border_color=theme.WARNING_FG,
                    )
                ]
            else:
                result_slot.controls = [
                    ui.info_card(
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.GPPP_BAD_OUTLINED if hasattr(ft.Icons, "GPPP_BAD_OUTLINED") else ft.Icons.CANCEL_OUTLINED, size=44, color=theme.DANGER_FG),
                                ui.status_badge("GEÇERSİZ BELGE", "INVALID"),
                                ft.Text(
                                    res.get("message") or "Belge bulunamadı veya geri çekilmiş.",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.DANGER_FG,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    "Doğrulama kodu geçersiz olabilir veya makbuz iptal edilmiş olabilir.",
                                    size=12,
                                    color=theme.TEXT_PRIMARY,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                        ),
                        padding=18,
                        bgcolor=theme.DANGER_BG,
                        border_color=theme.DANGER_FG,
                    )
                ]
        finally:
            query_btn.disabled = False
            app.page.update()

    query_btn.on_click = _run_verify
    token_field.on_submit = _run_verify

    controls: list[ft.Control] = [
        ui.section_header(
            "Makbuz Doğrulama (QR / Kod)",
            "Merkezi sunucuda belge geçerliliği sorgusu",
            action=(
                ft.TextButton(
                    content="Girişe Dön",
                    icon=ft.Icons.ARROW_BACK,
                    on_click=lambda _e: app.show_login(),
                )
                if is_public_mode
                else None
            ),
        ),
    ]
    if app.api.demo_mode:
        controls.append(ui.demo_banner())

    controls.extend(
        [
            ui.info_card(
                ft.Column(
                    spacing=10,
                    controls=[
                        ft.Text("Kod ile Doğrulama", size=15, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                        ft.Text(
                            "PDF makbuzun altındaki doğrulama kodunu veya QR kodun açtığı bağlantıyı girin.",
                            size=12,
                            color=theme.TEXT_MUTED,
                        ),
                        token_field,
                        ft.Row(controls=[query_btn]),
                    ],
                ),
                padding=14,
            ),
            result_slot,
            ui.info_card(
                ft.Column(
                    spacing=6,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.CAMERA_ALT_OUTLINED, color=theme.PRIMARY, size=20),
                                ft.Text(
                                    "Telefon Kamerasıyla QR Okutma",
                                    size=14,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.PRIMARY,
                                ),
                            ],
                        ),
                        ft.Text(
                            "1. Başka bir ekrandaki veya çıktı alınmış PDF makbuzdaki QR kodu Android telefonunuzun yerleşik kamerası / QR okuyucusu ile okutun.\n"
                            "2. Tarayıcı doğrudan merkezi sunucudaki Türkçe doğrulama sayfasını açar.\n"
                            "3. PDF kendi telefonunuzdaysa makbuz detayındaki 'Uygulamada Kodla Doğrula' veya 'Tarayıcıda Aç' butonlarını kullanabilirsiniz.\n"
                            "4. QR kod bir banka ödeme kodu değildir; para transferi başlatmaz.",
                            size=12,
                            color=theme.TEXT_MUTED,
                        ),
                    ],
                ),
                padding=14,
            ),
        ]
    )

    if prefill_token:
        _run_verify()

    return ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True, controls=controls)
