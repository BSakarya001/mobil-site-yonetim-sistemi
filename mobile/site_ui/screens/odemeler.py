"""Ödemeler, Dekont Yükleme, Onay/Red, Manuel Tahsilat ve QR Kodlu PDF Makbuz ekranı (Geliştirici B)."""

from __future__ import annotations

import os
import sys
import tempfile
import uuid
from datetime import date
from pathlib import Path
from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import (
    PAYMENT_REQUEST_STATUS_LABELS,
    format_iso_date_tr,
    format_kurus_tl,
    format_period_tr,
    label_for,
    parse_tl_to_kurus,
)


def build_odemeler_screen(app: Any, preselect_due_id: int | None = None) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "RESIDENT")).upper()

    body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
    state: dict[str, Any] = {
        "dues": [],
        "requests": [],
        "payments": [],
        "selected_attachment": None,
        "manual_idempotency_key": f"manual-{uuid.uuid4().hex}",
        # Yalnızca ADMIN rolü için analiz sekmesi durumu (varsayılan: mevcut işlemler sekmesi)
        "admin_tab": "operations",  # "operations" | "analytics"
        "analytics": None,
        "analytics_error": None,
        "analytics_loading": False,
        "filter_period": None,  # None = Tüm dönemler
        "filter_block_id": None,  # None = Tüm bloklar (grafikler her zaman tüm blokları gösterir)
        "filter_payment_tier": None,  # None | "FULL" | "PARTIAL" | "NONE"
        "filter_overdue_only": False,  # Bağımsız vadesi geçmiş filtresi
        "filter_search": "",
        "analytics_limit": 50,
    }

    attachment_label = ft.Text("Seçili dekont yok (isteğe bağlı, JPEG/PNG ≤ 5 MB)", size=12, color=theme.TEXT_MUTED)

    def _on_file_picked(e: ft.FilePickerResultEvent) -> None:
        if e.files:
            picked = e.files[0]
            state["selected_attachment"] = picked.path
            attachment_label.value = f"Seçili dekont: {picked.name}"
            attachment_label.color = theme.SUCCESS_FG
        else:
            state["selected_attachment"] = None
            attachment_label.value = "Seçili dekont yok (isteğe bağlı, JPEG/PNG ≤ 5 MB)"
            attachment_label.color = theme.TEXT_MUTED
        app.page.update()

    file_picker = ft.FilePicker(on_result=_on_file_picked)
    app.register_service(file_picker)

    def _save_temp_file(raw_bytes: bytes, filename: str) -> Path:
        safe_name = Path(filename).name or "makbuz.pdf"
        out_dir = Path(tempfile.gettempdir()) / "mobil_site_yonetim_files"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / safe_name
        out_path.write_bytes(raw_bytes)
        return out_path

    async def _download_and_share_pdf(receipt_id: int) -> None:
        try:
            pdf_bytes, filename = app.api.download_receipt_pdf(receipt_id)
            saved_path = _save_temp_file(pdf_bytes, filename)
            try:
                share_srv = ft.Share()
                app.register_service(share_srv)
                await share_srv.share_files(
                    [ft.ShareFile(path=str(saved_path), mime_type="application/pdf", name=saved_path.name)],
                    title="Tahsilat Makbuzu PDF",
                    text="QR kodlu Tahsilat Makbuzu",
                )
            except Exception:
                # Masaüstü ortamda yerel PDF görüntüleyiciyle aç
                if sys.platform.startswith("win"):
                    os.startfile(str(saved_path))  # type: ignore[attr-defined]
            ui.show_snack(app.page, f"Makbuz PDF indirildi: {saved_path.name}", kind="success")
        except ApiError as exc:
            ui.show_snack(app.page, exc.message, kind="error")

    def _open_receipt_modal(receipt_id: int) -> None:
        try:
            rec = app.api.get_receipt(receipt_id)
        except ApiError as exc:
            ui.show_snack(app.page, exc.message, kind="error")
            return

        verify_url = str(rec.get("verification_url", ""))
        verify_token = str(rec.get("verification_token", ""))

        async def _on_pdf_click(_ev: ft.ControlEvent) -> None:
            await _download_and_share_pdf(receipt_id)

        def _on_regen(_ev: ft.ControlEvent) -> None:
            try:
                updated = app.api.regenerate_receipt(receipt_id)
                ui.show_snack(
                    app.page,
                    f"PDF yeniden üretildi (Seri No değişmedi: {updated['receipt_no']}).",
                    kind="success",
                )
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")

        def _open_verify_in_app(_ev: ft.ControlEvent) -> None:
            app.page.pop_dialog()
            app.navigate("makbuz_dogrulama", prefill_token=verify_token)

        modal_actions: list[ft.Control] = [
            ft.Row(
                controls=[
                    ui.primary_button(
                        "PDF İndir / Paylaş",
                        icon=ft.Icons.PICTURE_AS_PDF,
                        bgcolor=theme.PRIMARY,
                        expand=True,
                        on_click=_on_pdf_click,
                    ),
                ],
            ),
            ft.Row(
                controls=[
                    ui.secondary_button(
                        "Uygulamada Kodla Doğrula",
                        icon=ft.Icons.VERIFIED_USER_OUTLINED,
                        expand=True,
                        on_click=_open_verify_in_app,
                    ),
                ],
            ),
            ft.Row(
                spacing=8,
                controls=[
                    ui.secondary_button(
                        "Tarayıcıda Aç",
                        icon=ft.Icons.OPEN_IN_BROWSER,
                        expand=True,
                        action=ft.OpenUrl(url=verify_url) if verify_url else None,
                    ),
                    ui.secondary_button(
                        "Kodu Kopyala",
                        icon=ft.Icons.COPY,
                        expand=True,
                        action=ft.CopyToClipboard(data=verify_token) if verify_token else None,
                        on_click=lambda _ev: ui.show_snack(app.page, "Doğrulama kodu panoya kopyalandı.", kind="info"),
                    ),
                ],
            ),
        ]
        if role == "ADMIN":
            modal_actions.append(
                ft.TextButton(
                    content="PDF'i Yeniden Üret (Aynı Seri & QR)",
                    icon=ft.Icons.REFRESH,
                    on_click=_on_regen,
                )
            )

        dlg = ft.AlertDialog(
            title=ft.Text(f"Makbuz — {rec.get('receipt_no')}"),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ui.status_badge(
                        "Geçerli Belge" if rec.get("verification_status") == "ACTIVE" else "Geri Çekilmiş",
                        str(rec.get("verification_status", "ACTIVE")),
                    ),
                    ft.Text(f"Daire: {rec.get('block_name')} — Daire {rec.get('apartment_number')}", size=13),
                    ft.Text(f"Dönem: {format_period_tr(rec.get('period'))} • Tutar: {format_kurus_tl(rec.get('amount_kurus'))}", size=13, weight=ft.FontWeight.W_600),
                    ft.Text(f"Ödeme Tarihi: {format_iso_date_tr(rec.get('paid_at'))}", size=12, color=theme.TEXT_MUTED),
                    ft.Text(f"PDF Durumu: {rec.get('pdf_status')}", size=12, color=theme.TEXT_MUTED),
                    ft.Divider(height=1),
                    ft.Text("Doğrulama Kodu:", size=11, color=theme.TEXT_MUTED),
                    ft.Text(verify_token, size=11, selectable=True, color=theme.PRIMARY),
                    ft.Text("QR Doğrulama Bağlantısı:", size=11, color=theme.TEXT_MUTED),
                    ft.Text(verify_url, size=11, selectable=True, color=theme.SECONDARY),
                    ft.Divider(height=1),
                    *modal_actions,
                ],
            ),
            actions=[
                ft.TextButton(content="Kapat", on_click=lambda _ev: app.page.pop_dialog()),
            ],
        )
        app.page.show_dialog(dlg)

    def _load_analytics(*, reset_limit: bool = False, rerender: bool = True) -> None:
        """Yalnızca yönetici analiz verisini yükler; olası hata mevcut ödeme işlemlerini etkilemez."""
        if role != "ADMIN":
            return
        if reset_limit:
            state["analytics_limit"] = 50
        state["analytics_loading"] = True
        state["analytics_error"] = None
        try:
            data = app.api.get_admin_dues_analytics(
                period=state["filter_period"],
                block_id=state["filter_block_id"],
                payment_tier=state["filter_payment_tier"],
                overdue_only=bool(state["filter_overdue_only"]),
                search=state["filter_search"],
                limit=int(state["analytics_limit"]),
                offset=0,
            )
            state["analytics"] = data
            state["analytics_error"] = None
        except ApiError as exc:
            state["analytics_error"] = exc.message
        finally:
            state["analytics_loading"] = False
        if rerender:
            _render()
            app.page.update()

    def _load() -> None:
        body.controls = [ui.loading_view("Ödeme ve makbuz kayıtları yükleniyor...")]
        app.page.update()
        try:
            state["payments"] = app.api.list_payments()
            if role in {"ADMIN", "RESIDENT"}:
                state["dues"] = app.api.list_dues()
                state["requests"] = app.api.list_payment_requests()
            if role == "ADMIN":
                # Analiz yüklemesi kendi hata yalıtımına sahiptir; hata verse bile mevcut ekran çalışır
                _load_analytics(rerender=False)
            _render()
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _approve_request(req_id: int, btn: ft.FilledButton) -> None:
        btn.disabled = True
        app.page.update()
        try:
            res = app.api.approve_payment_request(req_id)
            ui.show_snack(
                app.page,
                f"Ödeme onaylandı. Makbuz: {res['receipt_no']} | Kalan: {format_kurus_tl(res['remaining_kurus'])}",
                kind="success",
            )
            _load()
        except ApiError as exc:
            ui.show_snack(app.page, exc.message, kind="error")
            btn.disabled = False
            app.page.update()

    def _open_reject_dialog(req_id: int) -> None:
        reason_f = ft.TextField(
            label="Ret Gerekçesi (zorunlu)",
            hint_text="Örn. Havale referansı banka ekstresinde bulunamadı.",
            multiline=True,
            min_lines=2,
        )
        reject_btn = ui.primary_button("Reddet", icon=ft.Icons.CANCEL, bgcolor=theme.DANGER_FG)

        def _submit(_ev: ft.ControlEvent) -> None:
            if len((reason_f.value or "").strip()) < 3:
                ui.show_snack(app.page, "Ret gerekçesi en az 3 karakter olmalıdır.", kind="warning")
                return
            reject_btn.disabled = True
            app.page.update()
            try:
                app.api.reject_payment_request(req_id, reason_f.value.strip())
                app.page.pop_dialog()
                ui.show_snack(app.page, "Ödeme bildirimi reddedildi; borç değişmedi.", kind="info")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                reject_btn.disabled = False
                app.page.update()

        reject_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Ödeme Bildirimini Reddet"),
            scrollable=True,
            content=ft.Column(tight=True, spacing=8, controls=[reason_f]),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                reject_btn,
            ],
        )
        app.page.show_dialog(dlg)

    async def _share_or_open_attachment(saved: Path) -> None:
        try:
            share_srv = ft.Share()
            app.register_service(share_srv)
            await share_srv.share_files(
                [ft.ShareFile(path=str(saved), name=saved.name)],
                title="Ödeme Dekontu",
            )
        except Exception:
            if sys.platform.startswith("win"):
                os.startfile(str(saved))  # type: ignore[attr-defined]
        ui.show_snack(app.page, f"Dekont hazırlandı: {saved.name}", kind="success")

    def _open_attachment_preview(req_id: int) -> None:
        try:
            raw, fname = app.api.download_attachment(req_id)
            saved = _save_temp_file(raw, fname)
        except ApiError as exc:
            ui.show_snack(app.page, exc.message, kind="error")
            return

        preview_box = ft.Container(
            height=240,
            border_radius=ft.BorderRadius.all(14),
            bgcolor=theme.SURFACE_ALT,
            border=ft.Border.all(1, theme.BORDER),
            padding=ft.Padding.all(6),
            alignment=ft.Alignment.CENTER,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Image(
                src=raw,
                height=228,
                fit=ft.BoxFit.CONTAIN,
                error_content=ft.Text(
                    "Dekont görseli önizlenemedi; Paylaş / İndir ile açabilirsiniz.",
                    size=12,
                    color=theme.TEXT_MUTED,
                    text_align=ft.TextAlign.CENTER,
                ),
            ),
        )

        dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE,
            title=ft.Text("Dekont Önizlemesi", size=16, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    preview_box,
                    ft.Text(
                        f"Dosya: {saved.name}",
                        size=11.5,
                        color=theme.TEXT_MUTED,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
            ),
            actions=[
                ft.TextButton(content="Kapat", on_click=lambda _ev: app.page.pop_dialog()),
                ui.secondary_button(
                    "Paylaş / İndir",
                    icon=ft.Icons.SHARE_OUTLINED,
                    on_click=lambda _ev, p=saved: app.page.run_task(_share_or_open_attachment, p),
                ),
            ],
        )
        app.page.show_dialog(dlg)

    def _build_resident_form() -> ft.Control:
        open_dues = [d for d in state["dues"] if int(d.get("remaining_kurus", 0)) > 0]
        if not open_dues:
            return ui.info_card(
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.CHECK_CIRCLE, color=theme.SUCCESS_FG),
                        ft.Text("Açık borcunuz bulunmuyor.", size=13, color=theme.SUCCESS_FG, weight=ft.FontWeight.W_600),
                    ],
                ),
                bgcolor=theme.SUCCESS_BG,
                border_color=theme.SUCCESS_FG,
            )

        default_due_id = str(
            preselect_due_id
            if preselect_due_id and any(d["id"] == preselect_due_id for d in open_dues)
            else open_dues[0]["id"]
        )
        due_dd = ft.Dropdown(
            label="Ödeme Yapılacak Borç",
            value=default_due_id,
            options=[
                ft.DropdownOption(
                    key=str(d["id"]),
                    text=f"{d['period']} • Kalan {format_kurus_tl(d['remaining_kurus'])}",
                )
                for d in open_dues
            ],
        )
        amount_f = ft.TextField(
            label="Ödeme Tutarı (TL)",
            hint_text="Örn. 500 veya 1500",
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        ref_f = ft.TextField(
            label="Havale / EFT Referans No",
            hint_text="Örn. EFT-202612-001",
        )
        submit_btn = ui.primary_button("Ödeme Bildirimini Gönder", icon=ft.Icons.SEND, bgcolor=theme.SECONDARY, expand=True)

        def _submit(_ev: ft.ControlEvent) -> None:
            if not due_dd.value:
                ui.show_snack(app.page, "Lütfen bir borç seçin.", kind="warning")
                return
            try:
                kurus = parse_tl_to_kurus(amount_f.value or "")
            except ValueError as err:
                ui.show_snack(app.page, str(err), kind="warning")
                return
            if len((ref_f.value or "").strip()) < 2:
                ui.show_snack(app.page, "Havale/EFT referans numarası zorunludur.", kind="warning")
                return

            submit_btn.disabled = True
            app.page.update()
            try:
                app.api.create_payment_request(
                    int(due_dd.value),
                    kurus,
                    ref_f.value.strip(),
                    attachment_path=state["selected_attachment"],
                )
                state["selected_attachment"] = None
                attachment_label.value = "Seçili dekont yok (isteğe bağlı, JPEG/PNG ≤ 5 MB)"
                attachment_label.color = theme.TEXT_MUTED
                ui.show_snack(
                    app.page,
                    "Ödeme bildirimi gönderildi. Yönetici onayına kadar borcunuz değişmez.",
                    kind="success",
                )
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                submit_btn.disabled = False
                app.page.update()

        submit_btn.on_click = _submit

        return ui.info_card(
            ft.Column(
                spacing=10,
                controls=[
                    ft.Text("Yeni Ödeme Bildirimi", size=15, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                    ft.Text(
                        "Gerçek para transferi yapılmaz; yaptığınız havale/EFT bildirimini yönetici onayına iletirsiniz.",
                        size=12,
                        color=theme.TEXT_MUTED,
                    ),
                    due_dd,
                    amount_f,
                    ref_f,
                    ft.Row(
                        spacing=8,
                        controls=[
                            ui.secondary_button(
                                "Dekont Seç (JPEG/PNG)",
                                icon=ft.Icons.ATTACH_FILE,
                                expand=True,
                                action=ft.PickFiles(
                                    file_picker=file_picker,
                                    dialog_title="Dekont Görseli Seçin",
                                    file_type=ft.FilePickerFileType.CUSTOM,
                                    allowed_extensions=["jpg", "jpeg", "png"],
                                ),
                            ),
                        ],
                    ),
                    attachment_label,
                    ft.Row(controls=[submit_btn]),
                ],
            ),
            padding=14,
        )

    def _build_admin_manual_form() -> ft.Control:
        open_dues = [d for d in state["dues"] if int(d.get("remaining_kurus", 0)) > 0]
        if not open_dues:
            return ui.empty_view("Açık borç yok", "Manuel tahsilat için açık borcu bulunan daire yok.")

        default_due_id = str(
            preselect_due_id
            if preselect_due_id and any(d["id"] == preselect_due_id for d in open_dues)
            else open_dues[0]["id"]
        )
        due_dd = ft.Dropdown(
            label="Daire / Dönem Borcu",
            value=default_due_id,
            text_size=12,
            expand=True,
            options=[
                ft.DropdownOption(
                    key=str(d["id"]),
                    text=f"{d['block_name']} D.{d['apartment_number']} • {d['period']} • {format_kurus_tl(d['remaining_kurus'])}",
                )
                for d in open_dues
            ],
        )
        amount_f = ft.TextField(label="Tahsilat Tutarı (TL)", hint_text="Örn. 500", keyboard_type=ft.KeyboardType.NUMBER)
        date_f = ft.TextField(label="Ödeme Tarihi (YYYY-MM-DD)", value=date.today().isoformat())
        note_f = ft.TextField(label="Açıklama (opsiyonel)", hint_text="Örn. Elden/banka tahsilatı")
        save_btn = ui.primary_button("Manuel Tahsilatı Kaydet", icon=ft.Icons.POINT_OF_SALE, bgcolor=theme.PRIMARY, expand=True)

        def _submit(_ev: ft.ControlEvent) -> None:
            if not due_dd.value:
                return
            try:
                kurus = parse_tl_to_kurus(amount_f.value or "")
            except ValueError as err:
                ui.show_snack(app.page, str(err), kind="warning")
                return
            save_btn.disabled = True
            app.page.update()
            try:
                res = app.api.create_manual_payment(
                    int(due_dd.value),
                    kurus,
                    (date_f.value or date.today().isoformat()).strip(),
                    idempotency_key=state["manual_idempotency_key"],
                    note=note_f.value,
                )
                # Başarılı işlem sonrası bir sonraki kayıt için yeni idempotency anahtarı üret
                state["manual_idempotency_key"] = f"manual-{uuid.uuid4().hex}"
                ui.show_snack(
                    app.page,
                    f"Tahsilat kaydedildi. Makbuz: {res['receipt_no']}",
                    kind="success",
                )
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        return ui.info_card(
            ft.Column(
                spacing=10,
                controls=[
                    ft.Text("Doğrudan Manuel Tahsilat", size=15, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                    ft.Row(controls=[due_dd]),
                    amount_f,
                    date_f,
                    note_f,
                    ft.Row(controls=[save_btn]),
                ],
            ),
            padding=14,
        )

    def _build_admin_tab_switcher() -> ft.Control:
        """Yönetici için mevcut işlemler ile blok analizi arasında zarif sekme geçişi."""
        active_tab = state["admin_tab"]

        def _tab_btn(tab_key: str, label: str, icon: ft.IconData) -> ft.Container:
            selected = active_tab == tab_key
            bg = theme.PRIMARY if (selected and tab_key == "operations") else (
                theme.ICE_TURQUOISE if selected else "transparent"
            )
            fg = theme.NAVY_DEEP if selected else theme.TEXT_SECONDARY
            return ft.Container(
                expand=True,
                height=40,
                border_radius=ft.BorderRadius.all(13),
                bgcolor=bg,
                alignment=ft.Alignment.CENTER,
                ink=True,
                padding=ft.Padding.symmetric(horizontal=8),
                on_click=lambda _e, k=tab_key: _switch_admin_tab(k),
                content=ft.Row(
                    spacing=5,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(icon, size=15, color=fg),
                        ft.Text(
                            label,
                            size=11.5,
                            weight=ft.FontWeight.W_700 if selected else ft.FontWeight.W_500,
                            color=fg,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            )

        return ft.Container(
            bgcolor=theme.DOCK_BG,
            border=ft.Border.all(1, theme.BORDER_SUBTLE),
            border_radius=ft.BorderRadius.all(16),
            padding=ft.Padding.all(4),
            content=ft.Row(
                spacing=4,
                controls=[
                    _tab_btn("operations", "İşlemler & Makbuz", ft.Icons.RECEIPT_LONG_ROUNDED),
                    _tab_btn("analytics", "Blok Analizi & Borç", ft.Icons.BAR_CHART_ROUNDED),
                ],
            ),
        )

    def _switch_admin_tab(tab_key: str) -> None:
        if state["admin_tab"] == tab_key:
            return
        state["admin_tab"] = tab_key
        if tab_key == "analytics" and state["analytics"] is None and not state["analytics_error"]:
            _load_analytics(rerender=True)
            return
        _render()
        app.page.update()

    def _toggle_block_filter(block_id: int | None) -> None:
        if block_id is not None and state["filter_block_id"] == block_id:
            state["filter_block_id"] = None
        else:
            state["filter_block_id"] = block_id
        _load_analytics(reset_limit=True, rerender=True)

    def _select_period_filter(period: str | None) -> None:
        if state["filter_period"] == period:
            return
        state["filter_period"] = period
        _load_analytics(reset_limit=True, rerender=True)

    def _select_tier_filter(tier: str | None) -> None:
        if state["filter_payment_tier"] == tier:
            return
        state["filter_payment_tier"] = tier
        _load_analytics(reset_limit=True, rerender=True)

    def _toggle_overdue_filter() -> None:
        state["filter_overdue_only"] = not bool(state["filter_overdue_only"])
        _load_analytics(reset_limit=True, rerender=True)

    def _filter_pill(
        label: str,
        *,
        selected: bool,
        on_click: Any,
        accent_bg: str = theme.ICE_TURQUOISE,
        accent_fg: str = theme.TEXT_ON_ICE,
        icon: ft.IconData | None = None,
    ) -> ft.Container:
        fg = accent_fg if selected else theme.TEXT_SECONDARY
        row_items: list[ft.Control] = []
        if icon is not None:
            row_items.append(ft.Icon(icon, size=13, color=fg))
        row_items.append(
            ft.Text(
                label,
                size=11.5,
                weight=ft.FontWeight.W_700 if selected else ft.FontWeight.W_500,
                color=fg,
                max_lines=1,
            )
        )
        return ft.Container(
            bgcolor=accent_bg if selected else theme.SURFACE_ALT,
            border=ft.Border.all(1, accent_bg if selected else theme.BORDER_SUBTLE),
            border_radius=ft.BorderRadius.all(18),
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            ink=True,
            on_click=on_click,
            content=ft.Row(
                tight=True,
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=row_items,
            ),
        )

    def _compact_tl(kurus: int) -> str:
        """Dar mobil grafik etiketleri için okunabilir kısa TL biçimi."""
        val = int(kurus or 0)
        tl = val / 100.0
        if abs(tl) >= 1_000_000:
            return f"{tl / 1_000_000:.1f}M ₺".replace(".", ",")
        if abs(tl) >= 10_000:
            return f"{tl / 1_000:.1f}B ₺".replace(".", ",")
        if val % 100 == 0:
            return f"{val // 100:,} ₺".replace(",", ".")
        return format_kurus_tl(val).replace(" TL", " ₺")

    def _build_admin_analytics_controls() -> list[ft.Control]:
        """Yöneticiye özel blok bazlı aidat grafikleri ve kişi bazlı borç takibi görünümü."""
        if state["analytics_error"]:
            return [
                ui.error_view(
                    f"Analiz verileri yüklenemedi: {state['analytics_error']}",
                    on_retry=lambda _e=None: _load_analytics(rerender=True),
                )
            ]

        analytics = state["analytics"]
        if analytics is None:
            return [ui.loading_view("Blok aidat analizleri yükleniyor...")]

        controls: list[ft.Control] = []
        site = analytics.get("site_summary") or {}
        blocks = list(analytics.get("blocks") or [])
        records = list(analytics.get("records") or [])
        records_total = int(analytics.get("records_total", 0))
        available_periods = list(analytics.get("available_periods") or [])
        selected_block_id = state["filter_block_id"]

        # 1. Dönem Seçici Şeridi
        period_pills: list[ft.Control] = [
            _filter_pill(
                "Tüm Dönemler",
                selected=state["filter_period"] is None,
                on_click=lambda _e: _select_period_filter(None),
            )
        ]
        for per in available_periods:
            period_pills.append(
                _filter_pill(
                    format_period_tr(per),
                    selected=state["filter_period"] == per,
                    on_click=lambda _e, p=per: _select_period_filter(p),
                )
            )

        controls.append(
            ui.info_card(
                ft.Column(
                    spacing=8,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text("Analiz Dönemi", size=12, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY),
                                ft.Text(
                                    format_period_tr(state["filter_period"]) if state["filter_period"] else "Tüm Dönemler",
                                    size=11.5,
                                    weight=ft.FontWeight.W_700,
                                    color=theme.ICE_TURQUOISE,
                                ),
                            ],
                        ),
                        ft.Row(
                            spacing=6,
                            scroll=ft.ScrollMode.AUTO,
                            controls=period_pills,
                        ),
                    ],
                ),
                padding=12,
                elevated=False,
            )
        )

        # 2. Site Geneli Aidat Tahsilat Özeti Kartı
        s_total = int(site.get("total_dues_kurus", 0))
        s_coll = int(site.get("collected_dues_kurus", 0))
        s_rem = int(site.get("remaining_debt_kurus", 0))
        s_rate_disp = str(site.get("collection_rate_display", "N/A"))
        s_ratio = min(1.0, max(0.0, (s_coll / s_total) if s_total > 0 else 0.0))

        def _mini_stat(label: str, val_text: str, val_color: str) -> ft.Container:
            return ft.Container(
                expand=True,
                bgcolor=theme.SURFACE_ALT,
                border=ft.Border.all(1, theme.BORDER_SUBTLE),
                border_radius=ft.BorderRadius.all(12),
                padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                content=ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(label, size=10.5, color=theme.TEXT_MUTED, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(
                            val_text,
                            size=13.5,
                            weight=ft.FontWeight.W_700,
                            color=val_color,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            )

        def _count_pill(label: str, count: int, bg: str, fg: str) -> ft.Container:
            return ft.Container(
                bgcolor=bg,
                border_radius=ft.BorderRadius.all(14),
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                content=ft.Text(
                    f"{label}: {count}",
                    size=10.5,
                    weight=ft.FontWeight.W_600,
                    color=fg,
                ),
            )

        controls.append(
            ui.info_card(
                ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column(
                                    spacing=1,
                                    expand=True,
                                    controls=[
                                        ft.Text("Site Geneli Aidat Özeti", size=14, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
                                        ft.Text(
                                            f"{site.get('total_blocks_count', 0)} blok • {site.get('billed_apartments_count', 0)} tahakkuklu daire",
                                            size=11,
                                            color=theme.TEXT_MUTED,
                                        ),
                                    ],
                                ),
                                ft.Container(
                                    bgcolor=theme.SECONDARY_SOFT,
                                    border=ft.Border.all(1, theme.TEAL_BRIGHT),
                                    border_radius=ft.BorderRadius.all(14),
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                                    content=ft.Text(
                                        f"Tahsilat {s_rate_disp}",
                                        size=12,
                                        weight=ft.FontWeight.W_700,
                                        color=theme.ICE_TURQUOISE_LIGHT,
                                    ),
                                ),
                            ],
                        ),
                        ft.ProgressBar(
                            value=s_ratio,
                            height=7,
                            color=theme.CHART_INCOME,
                            bgcolor=theme.CHART_TRACK,
                            border_radius=ft.BorderRadius.all(6),
                        ),
                        ft.Row(
                            spacing=6,
                            controls=[
                                _mini_stat("Toplam Tahakkuk", format_kurus_tl(s_total), theme.PRIMARY),
                                _mini_stat("Tahsil Edilen", format_kurus_tl(s_coll), theme.SUCCESS_FG),
                            ],
                        ),
                        ft.Row(
                            spacing=6,
                            controls=[
                                _mini_stat("Toplam Kalan Borç", format_kurus_tl(s_rem), theme.DANGER_FG if s_rem > 0 else theme.SUCCESS_FG),
                            ],
                        ),
                        ft.Row(
                            spacing=6,
                            run_spacing=6,
                            wrap=True,
                            controls=[
                                _count_pill("Tam Ödeyen", int(site.get("paid_apartments_count", 0)), theme.SUCCESS_BG, theme.SUCCESS_FG),
                                _count_pill("Kısmi Ödeyen", int(site.get("partial_apartments_count", 0)), theme.WARNING_BG, theme.WARNING_FG),
                                _count_pill("Hiç Ödemeyen", int(site.get("unpaid_apartments_count", 0)), theme.INFO_BG, theme.INFO_FG),
                                _count_pill("Vadesi Geçmiş", int(site.get("overdue_apartments_count", 0)), theme.DANGER_BG, theme.DANGER_FG),
                            ],
                        ),
                    ],
                ),
                padding=14,
            )
        )

        # 3. Blok Bazlı Yan Yana Karşılaştırma Grafiği (tüm bloklar her zaman görünür kalır!)
        controls.append(
            ui.section_header(
                "Blok Bazlı Aidat Karşılaştırması",
                "Detay için bir bloğa dokunun — diğer blok grafikleri korunur",
            )
        )

        if not blocks:
            controls.append(
                ui.empty_view(
                    "Blok kaydı bulunamadı",
                    "Blok bazlı aidat grafiği için en az bir blok ve aidat tahakkuku gereklidir.",
                )
            )
        else:
            max_val = max(
                [
                    max(int(b.get("total_dues_kurus", 0)), int(b.get("collected_kurus", 0)), int(b.get("remaining_kurus", 0)))
                    for b in blocks
                ]
                or [1]
            )
            max_val = max(max_val, 1)
            max_bar_h = 78.0
            use_scroll_width = len(blocks) >= 3

            bar_cards: list[ft.Control] = []
            for blk in blocks:
                b_id = int(blk["block_id"])
                b_name = str(blk["block_name"])
                b_dues = int(blk.get("total_dues_kurus", 0))
                b_coll = int(blk.get("collected_kurus", 0))
                b_rem = int(blk.get("remaining_kurus", 0))
                b_rate = str(blk.get("collection_rate_display", "N/A"))
                is_sel = selected_block_id == b_id

                coll_h = max(6.0, (b_coll / max_val) * max_bar_h) if b_coll > 0 else 4.0
                rem_h = max(6.0, (b_rem / max_val) * max_bar_h) if b_rem > 0 else 4.0

                card_content = ft.Column(
                    spacing=6,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    b_name,
                                    size=12.5,
                                    weight=ft.FontWeight.W_700,
                                    color=theme.ICE_TURQUOISE_LIGHT if is_sel else theme.PRIMARY,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                    expand=True,
                                ),
                                ft.Text(
                                    b_rate,
                                    size=11,
                                    weight=ft.FontWeight.W_700,
                                    color=theme.SUCCESS_FG if b_coll > 0 else theme.TEXT_MUTED,
                                ),
                            ],
                        ),
                        ft.Container(
                            height=max_bar_h + 18,
                            alignment=ft.Alignment.BOTTOM_CENTER,
                            content=ft.Row(
                                spacing=10,
                                alignment=ft.MainAxisAlignment.CENTER,
                                vertical_alignment=ft.CrossAxisAlignment.END,
                                controls=[
                                    ft.Column(
                                        spacing=3,
                                        tight=True,
                                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[
                                            ft.Text(
                                                _compact_tl(b_coll),
                                                size=9.5,
                                                weight=ft.FontWeight.W_600,
                                                color=theme.CHART_INCOME,
                                            ),
                                            ft.Container(
                                                width=28,
                                                height=coll_h,
                                                bgcolor=theme.CHART_INCOME if b_coll > 0 else theme.CHART_TRACK,
                                                border_radius=ft.BorderRadius.only(
                                                    top_left=8, top_right=8, bottom_left=3, bottom_right=3
                                                ),
                                            ),
                                        ],
                                    ),
                                    ft.Column(
                                        spacing=3,
                                        tight=True,
                                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[
                                            ft.Text(
                                                _compact_tl(b_rem),
                                                size=9.5,
                                                weight=ft.FontWeight.W_600,
                                                color=theme.CHART_EXPENSE if b_rem > 0 else theme.TEXT_MUTED,
                                            ),
                                            ft.Container(
                                                width=28,
                                                height=rem_h,
                                                bgcolor=theme.CHART_EXPENSE if b_rem > 0 else theme.CHART_TRACK,
                                                border_radius=ft.BorderRadius.only(
                                                    top_left=8, top_right=8, bottom_left=3, bottom_right=3
                                                ),
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ),
                        ft.Text(
                            f"Tahakkuk: {_compact_tl(b_dues)}",
                            size=10,
                            color=theme.TEXT_MUTED,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            "Seçili ✓ (kaldır)" if is_sel else "Detay için dokun",
                            size=9.5,
                            weight=ft.FontWeight.W_600,
                            color=theme.ICE_TURQUOISE if is_sel else theme.TEXT_MUTED,
                        ),
                    ],
                )

                bar_cards.append(
                    ft.Container(
                        width=148 if use_scroll_width else None,
                        expand=not use_scroll_width,
                        bgcolor=theme.SURFACE_ELEVATED if is_sel else theme.SURFACE_ALT,
                        border=ft.Border.all(
                            2 if is_sel else 1,
                            theme.ICE_TURQUOISE if is_sel else theme.BORDER_SUBTLE,
                        ),
                        border_radius=ft.BorderRadius.all(16),
                        padding=ft.Padding.all(10),
                        ink=True,
                        on_click=lambda _e, bid=b_id: _toggle_block_filter(bid),
                        content=card_content,
                    )
                )

            legend_row = ft.Row(
                spacing=12,
                wrap=True,
                controls=[
                    ft.Row(
                        tight=True,
                        spacing=4,
                        controls=[
                            ft.Container(width=10, height=10, bgcolor=theme.CHART_INCOME, border_radius=ft.BorderRadius.all(3)),
                            ft.Text("Tahsil Edilen", size=10.5, color=theme.TEXT_SECONDARY),
                        ],
                    ),
                    ft.Row(
                        tight=True,
                        spacing=4,
                        controls=[
                            ft.Container(width=10, height=10, bgcolor=theme.CHART_EXPENSE, border_radius=ft.BorderRadius.all(3)),
                            ft.Text("Kalan Borç", size=10.5, color=theme.TEXT_SECONDARY),
                        ],
                    ),
                ],
            )

            controls.append(
                ui.info_card(
                    ft.Column(
                        spacing=10,
                        controls=[
                            legend_row,
                            ft.Row(
                                spacing=8,
                                scroll=ft.ScrollMode.AUTO if use_scroll_width else None,
                                controls=bar_cards,
                            ),
                        ],
                    ),
                    padding=12,
                )
            )

            # 4. Blok Bazlı Ödeme Durumu Dağılımı (Tam / Kısmi / Hiç Ödemeyen Daireler)
            dist_rows: list[ft.Control] = [
                ft.Text(
                    "Bloklara Göre Daire Ödeme Durumu",
                    size=13,
                    weight=ft.FontWeight.W_700,
                    color=theme.PRIMARY,
                )
            ]
            for blk in blocks:
                b_id = int(blk["block_id"])
                is_sel = selected_block_id == b_id
                p_cnt = int(blk.get("paid_apartments_count", 0))
                pt_cnt = int(blk.get("partial_apartments_count", 0))
                u_cnt = int(blk.get("unpaid_apartments_count", 0))
                ov_cnt = int(blk.get("overdue_apartments_count", 0))
                tot_apts = p_cnt + pt_cnt + u_cnt

                segments: list[ft.Control] = []
                if tot_apts > 0:
                    if p_cnt > 0:
                        segments.append(ft.Container(expand=p_cnt, height=8, bgcolor=theme.SUCCESS_FG))
                    if pt_cnt > 0:
                        segments.append(ft.Container(expand=pt_cnt, height=8, bgcolor=theme.WARNING_FG))
                    if u_cnt > 0:
                        segments.append(ft.Container(expand=u_cnt, height=8, bgcolor=theme.DANGER_FG))
                else:
                    segments.append(ft.Container(expand=1, height=8, bgcolor=theme.CHART_TRACK))

                stacked_bar = ft.Container(
                    height=8,
                    border_radius=ft.BorderRadius.all(5),
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    bgcolor=theme.CHART_TRACK,
                    content=ft.Row(spacing=1, controls=segments),
                )

                dist_rows.append(
                    ft.Container(
                        bgcolor=theme.SURFACE_ELEVATED if is_sel else theme.SURFACE_ALT,
                        border=ft.Border.all(
                            1.5 if is_sel else 1,
                            theme.ICE_TURQUOISE if is_sel else theme.BORDER_SUBTLE,
                        ),
                        border_radius=ft.BorderRadius.all(14),
                        padding=ft.Padding.all(10),
                        ink=True,
                        on_click=lambda _e, bid=b_id: _toggle_block_filter(bid),
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(
                                            f"{blk['block_name']} ({tot_apts} daire)",
                                            size=12.5,
                                            weight=ft.FontWeight.W_700,
                                            color=theme.ICE_TURQUOISE_LIGHT if is_sel else theme.PRIMARY,
                                            expand=True,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                        ),
                                        ft.Text(
                                            f"Tahsilat: {blk.get('collection_rate_display', 'N/A')}",
                                            size=11.5,
                                            weight=ft.FontWeight.W_600,
                                            color=theme.ICE_TURQUOISE,
                                        ),
                                    ],
                                ),
                                stacked_bar,
                                ft.Row(
                                    spacing=8,
                                    run_spacing=4,
                                    wrap=True,
                                    controls=[
                                        ft.Text(f"Tam: {p_cnt}", size=10.5, weight=ft.FontWeight.W_600, color=theme.SUCCESS_FG),
                                        ft.Text(f"Kısmi: {pt_cnt}", size=10.5, weight=ft.FontWeight.W_600, color=theme.WARNING_FG),
                                        ft.Text(f"Hiç Ödemeyen: {u_cnt}", size=10.5, weight=ft.FontWeight.W_600, color=theme.INFO_FG),
                                        ft.Text(
                                            f"Vadesi Geçmiş: {ov_cnt}",
                                            size=10.5,
                                            weight=ft.FontWeight.W_600,
                                            color=theme.DANGER_FG if ov_cnt > 0 else theme.TEXT_MUTED,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )

            controls.append(ui.info_card(ft.Column(spacing=8, controls=dist_rows), padding=12))

        # 5. Kişi & Daire Bazlı Ayrıntılı Borç Takibi ve Filtreler
        selected_block_name = next(
            (str(b["block_name"]) for b in blocks if int(b["block_id"]) == selected_block_id),
            None,
        )
        detail_subtitle = (
            f"{selected_block_name} • {records_total} borç kaydı"
            if selected_block_name
            else f"Tüm bloklar • {records_total} borç kaydı"
        )
        reset_action = (
            ft.TextButton(
                content="Tüm Bloklar",
                on_click=lambda _e: _toggle_block_filter(None),
            )
            if selected_block_id is not None
            else None
        )
        controls.append(
            ui.section_header("Ayrıntılı Borç Takibi", detail_subtitle, action=reset_action)
        )

        search_f = ft.TextField(
            value=state["filter_search"],
            hint_text="Sakin adı veya daire no ara...",
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            expand=True,
            text_size=12.5,
            on_submit=lambda e: _apply_search(e.control.value or ""),
        )

        def _apply_search(raw_val: str) -> None:
            state["filter_search"] = (raw_val or "").strip()
            _load_analytics(reset_limit=True, rerender=True)

        search_row_controls: list[ft.Control] = [
            search_f,
            ui.secondary_button(
                "Ara",
                icon=ft.Icons.SEARCH,
                on_click=lambda _e: _apply_search(search_f.value or ""),
            ),
        ]
        if state["filter_search"]:
            search_row_controls.append(
                ft.IconButton(
                    icon=ft.Icons.CLEAR,
                    tooltip="Aramayı temizle",
                    icon_color=theme.TEXT_MUTED,
                    on_click=lambda _e: _apply_search(""),
                )
            )

        # Blok filtre çipleri (grafik seçimiyle 2 yönlü senkron)
        block_filter_pills: list[ft.Control] = [
            _filter_pill(
                "Tüm Bloklar",
                selected=selected_block_id is None,
                on_click=lambda _e: _toggle_block_filter(None),
            )
        ]
        for blk in blocks:
            b_id = int(blk["block_id"])
            block_filter_pills.append(
                _filter_pill(
                    str(blk["block_name"]),
                    selected=selected_block_id == b_id,
                    on_click=lambda _e, bid=b_id: _toggle_block_filter(bid),
                )
            )

        # Bağımsız ödeme seviyesi filtre çipleri + bağımsız vadesi geçmiş anahtarı
        tier_pills = [
            _filter_pill(
                "Tümü",
                selected=state["filter_payment_tier"] is None,
                on_click=lambda _e: _select_tier_filter(None),
            ),
            _filter_pill(
                "Hiç Ödemeyen",
                selected=state["filter_payment_tier"] == "NONE",
                on_click=lambda _e: _select_tier_filter("NONE"),
                accent_bg=theme.INFO_FG,
            ),
            _filter_pill(
                "Kısmi Ödeyen",
                selected=state["filter_payment_tier"] == "PARTIAL",
                on_click=lambda _e: _select_tier_filter("PARTIAL"),
                accent_bg=theme.WARNING_FG,
            ),
            _filter_pill(
                "Tam Ödeyen",
                selected=state["filter_payment_tier"] == "FULL",
                on_click=lambda _e: _select_tier_filter("FULL"),
                accent_bg=theme.SUCCESS_FG,
            ),
        ]

        overdue_toggle_pill = _filter_pill(
            "Sadece Vadesi Geçmiş",
            selected=bool(state["filter_overdue_only"]),
            on_click=lambda _e: _toggle_overdue_filter(),
            accent_bg=theme.DANGER_FG,
            accent_fg=theme.NAVY_DEEP,
            icon=ft.Icons.ERROR_OUTLINE,
        )

        controls.append(
            ui.info_card(
                ft.Column(
                    spacing=8,
                    controls=[
                        ft.Row(spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=search_row_controls),
                        ft.Row(spacing=6, scroll=ft.ScrollMode.AUTO, controls=block_filter_pills),
                        ft.Row(spacing=6, run_spacing=6, wrap=True, controls=[*tier_pills, overdue_toggle_pill]),
                    ],
                ),
                padding=12,
                elevated=False,
            )
        )

        if not records:
            controls.append(
                ui.empty_view(
                    "Eşleşen borç kaydı yok",
                    "Seçilen arama, blok, dönem veya ödeme durumu filtresine uyan kayıt bulunamadı.",
                )
            )
        else:
            for rec in records:
                tier = str(rec.get("payment_tier", "NONE")).upper()
                is_ov = bool(rec.get("is_overdue", False))
                amt = int(rec.get("amount_kurus", 0))
                paid = int(rec.get("paid_kurus", 0))
                rem = int(rec.get("remaining_kurus", 0))

                if tier == "FULL":
                    tier_badge = ui.status_badge("Tam Ödendi", "PAID")
                elif tier == "PARTIAL":
                    tier_badge = ui.status_badge("Kısmi Ödendi", "PARTIAL")
                else:
                    tier_badge = ui.status_badge("Hiç Ödemedi", "UNPAID")

                badges: list[ft.Control] = [tier_badge]
                if is_ov:
                    badges.append(ui.status_badge("Vadesi Geçmiş", "OVERDUE"))

                controls.append(
                    ui.info_card(
                        ft.Column(
                            spacing=8,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=8,
                                    controls=[
                                        ft.Text(
                                            str(rec.get("resident_names") or "Atanmamış"),
                                            size=13.5,
                                            weight=ft.FontWeight.W_700,
                                            color=theme.PRIMARY,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            expand=True,
                                        ),
                                        ft.Container(
                                            bgcolor=theme.SURFACE_ALT,
                                            border=ft.Border.all(1, theme.BORDER_SUBTLE),
                                            border_radius=ft.BorderRadius.all(10),
                                            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                            content=ft.Text(
                                                f"{rec.get('block_name')} • D.{rec.get('apartment_number')}",
                                                size=11,
                                                weight=ft.FontWeight.W_600,
                                                color=theme.ICE_TURQUOISE,
                                            ),
                                        ),
                                    ],
                                ),
                                ft.Text(
                                    f"Dönem: {format_period_tr(rec.get('period'))} • Vade: {format_iso_date_tr(rec.get('due_date'))}",
                                    size=11,
                                    color=theme.TEXT_MUTED,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Row(spacing=6, run_spacing=6, wrap=True, controls=badges),
                                ft.Container(
                                    bgcolor=theme.SURFACE_ALT,
                                    border=ft.Border.all(1, theme.BORDER_SUBTLE),
                                    border_radius=ft.BorderRadius.all(12),
                                    padding=ft.Padding.symmetric(horizontal=8, vertical=7),
                                    content=ft.Row(
                                        spacing=4,
                                        controls=[
                                            ft.Column(
                                                spacing=1,
                                                expand=True,
                                                controls=[
                                                    ft.Text("Aidat", size=9.5, color=theme.TEXT_MUTED),
                                                    ft.Text(
                                                        format_kurus_tl(amt),
                                                        size=10.5,
                                                        weight=ft.FontWeight.W_600,
                                                        color=theme.PRIMARY,
                                                        max_lines=1,
                                                        overflow=ft.TextOverflow.ELLIPSIS,
                                                    ),
                                                ],
                                            ),
                                            ft.Column(
                                                spacing=1,
                                                expand=True,
                                                controls=[
                                                    ft.Text("Ödenen", size=9.5, color=theme.TEXT_MUTED),
                                                    ft.Text(
                                                        format_kurus_tl(paid),
                                                        size=10.5,
                                                        weight=ft.FontWeight.W_600,
                                                        color=theme.SUCCESS_FG if paid > 0 else theme.TEXT_MUTED,
                                                        max_lines=1,
                                                        overflow=ft.TextOverflow.ELLIPSIS,
                                                    ),
                                                ],
                                            ),
                                            ft.Column(
                                                spacing=1,
                                                expand=True,
                                                controls=[
                                                    ft.Text("Kalan Borç", size=9.5, color=theme.TEXT_MUTED),
                                                    ft.Text(
                                                        format_kurus_tl(rem),
                                                        size=10.5,
                                                        weight=ft.FontWeight.W_700,
                                                        color=theme.DANGER_FG if rem > 0 else theme.SUCCESS_FG,
                                                        max_lines=1,
                                                        overflow=ft.TextOverflow.ELLIPSIS,
                                                    ),
                                                ],
                                            ),
                                        ],
                                    ),
                                ),
                            ],
                        ),
                        padding=12,
                    )
                )

            if len(records) < records_total:
                def _load_more(_e: ft.ControlEvent) -> None:
                    state["analytics_limit"] = min(200, int(state["analytics_limit"]) + 50)
                    _load_analytics(rerender=True)

                controls.append(
                    ft.Column(
                        spacing=6,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                f"Gösterilen: {len(records)} / {records_total} kayıt",
                                size=11,
                                color=theme.TEXT_MUTED,
                            ),
                            ui.secondary_button(
                                "Daha Fazla Göster",
                                icon=ft.Icons.EXPAND_MORE,
                                on_click=_load_more,
                            ),
                        ],
                    )
                )

        return controls

    def _render() -> None:
        controls: list[ft.Control] = [
            ui.section_header(
                "Ödemeler ve Makbuzlar",
                "Salt okunur tahsilat listesi" if role == "AUDITOR" else "Bildirimler, tahsilatlar ve QR kodlu makbuzlar",
                action=ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda _e: _load()),
            )
        ]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        if role == "ADMIN":
            controls.append(_build_admin_tab_switcher())
            if state["admin_tab"] == "analytics":
                controls.extend(_build_admin_analytics_controls())
                body.controls = controls
                return

        if role == "RESIDENT":
            controls.append(_build_resident_form())

        if role in {"ADMIN", "RESIDENT"}:
            reqs = state["requests"]
            controls.append(
                ui.section_header(
                    "Ödeme Bildirimleri",
                    f"{len(reqs)} kayıt",
                )
            )
            if not reqs:
                controls.append(ui.empty_view("Ödeme bildirimi yok", "Henüz gönderilmiş ödeme bildirimi bulunmuyor."))
            else:
                for req in reqs:
                    st = str(req.get("status", "PENDING"))
                    req_controls: list[ft.Control] = [
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(
                                    f"{req.get('block_name')} D.{req.get('apartment_number')} • {req.get('period')}",
                                    size=14,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.PRIMARY,
                                    expand=True,
                                ),
                                ui.status_badge(label_for(PAYMENT_REQUEST_STATUS_LABELS, st), st),
                            ],
                        ),
                        ft.Text(
                            f"Tutar: {format_kurus_tl(req.get('amount_kurus'))} • Ref: {req.get('reference')}",
                            size=13,
                            weight=ft.FontWeight.W_600,
                        ),
                        ft.Text(
                            f"Gönderen: {req.get('resident_name')} • {format_iso_date_tr(req.get('created_at'))}",
                            size=11,
                            color=theme.TEXT_MUTED,
                        ),
                    ]
                    if req.get("rejection_reason"):
                        req_controls.append(
                            ft.Text(
                                f"Ret Gerekçesi: {req['rejection_reason']}",
                                size=12,
                                color=theme.DANGER_FG,
                            )
                        )
                    if req.get("has_attachment"):
                        req_controls.append(
                            ft.Row(
                                controls=[
                                    ui.secondary_button(
                                        "Dekontu Önizle",
                                        icon=ft.Icons.IMAGE_OUTLINED,
                                        expand=True,
                                        on_click=lambda _e, rid=int(req["id"]): _open_attachment_preview(rid),
                                    ),
                                ],
                            )
                        )
                    if role == "ADMIN" and st == "PENDING":
                        approve_btn = ui.primary_button(
                            "Onayla",
                            icon=ft.Icons.CHECK,
                            bgcolor=theme.SUCCESS_FG,
                            expand=True,
                        )
                        approve_btn.on_click = lambda _e, rid=int(req["id"]), b=approve_btn: _approve_request(rid, b)
                        req_controls.append(
                            ft.Row(
                                spacing=8,
                                controls=[
                                    approve_btn,
                                    ui.primary_button(
                                        "Reddet",
                                        icon=ft.Icons.CLOSE,
                                        bgcolor=theme.DANGER_FG,
                                        expand=True,
                                        on_click=lambda _e, rid=int(req["id"]): _open_reject_dialog(rid),
                                    ),
                                ],
                            )
                        )
                    controls.append(ui.info_card(ft.Column(spacing=8, controls=req_controls), padding=12))

        if role == "ADMIN":
            controls.append(_build_admin_manual_form())

        payments = state["payments"]
        controls.append(ui.section_header("Onaylı Tahsilatlar ve Makbuzlar", f"{len(payments)} tahsilat"))
        if not payments:
            controls.append(ui.empty_view("Tahsilat kaydı yok", "Henüz onaylanmış ödeme kaydı bulunmuyor."))
        else:
            for pay in payments:
                rec_id = pay.get("receipt_id")
                pay_controls: list[ft.Control] = [
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                f"{pay.get('block_name')} D.{pay.get('apartment_number')} • {pay.get('period')}",
                                size=14,
                                weight=ft.FontWeight.W_600,
                                color=theme.PRIMARY,
                                expand=True,
                            ),
                            ft.Text(
                                format_kurus_tl(pay.get("amount_kurus")),
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=theme.SUCCESS_FG,
                            ),
                        ],
                    ),
                    ft.Text(
                        f"Makbuz: {pay.get('receipt_no') or 'Hazırlanıyor'} • Tarih: {format_iso_date_tr(pay.get('paid_at'))}",
                        size=12,
                        color=theme.TEXT_MUTED,
                    ),
                ]
                if rec_id:
                    pay_controls.append(
                        ft.Row(
                            spacing=8,
                            controls=[
                                ui.primary_button(
                                    "Makbuz & QR",
                                    icon=ft.Icons.QR_CODE_2,
                                    bgcolor=theme.SECONDARY,
                                    expand=True,
                                    on_click=lambda _e, rid=int(rec_id): _open_receipt_modal(rid),
                                ),
                                ui.secondary_button(
                                    "PDF İndir",
                                    icon=ft.Icons.PICTURE_AS_PDF,
                                    expand=True,
                                    on_click=lambda _e, rid=int(rec_id): app.page.run_task(_download_and_share_pdf, rid),
                                ),
                            ],
                        )
                    )
                controls.append(ui.info_card(ft.Column(spacing=6, controls=pay_controls), padding=12))

        body.controls = controls

    _load()
    return body
