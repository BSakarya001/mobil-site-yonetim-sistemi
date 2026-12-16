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

    def _load() -> None:
        body.controls = [ui.loading_view("Ödeme ve makbuz kayıtları yükleniyor...")]
        app.page.update()
        try:
            state["payments"] = app.api.list_payments()
            if role in {"ADMIN", "RESIDENT"}:
                state["dues"] = app.api.list_dues()
                state["requests"] = app.api.list_payment_requests()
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
