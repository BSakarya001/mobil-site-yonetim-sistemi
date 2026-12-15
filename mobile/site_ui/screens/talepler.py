"""Arıza / Şikâyet Talepleri ekranı (Geliştirici B)."""

from __future__ import annotations

from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import TICKET_STATUS_LABELS, format_iso_date_tr, label_for


def build_talepler_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "")).upper()
    if role not in {"ADMIN", "RESIDENT"}:
        return ui.empty_view(
            "Yetkisiz Ekran",
            "Arıza ve talep modülü yalnızca Site Sakini ve Site Yöneticisi için açıktır.",
            icon=ft.Icons.LOCK_OUTLINE,
        )

    body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
    status_filter = ft.Dropdown(
        label="Durum Filtresi",
        value="ALL",
        dense=True,
        expand=True,
        options=[
            ft.DropdownOption(key="ALL", text="Tüm Talepler"),
            ft.DropdownOption(key="OPEN", text="Açık"),
            ft.DropdownOption(key="IN_PROGRESS", text="İşlemde"),
            ft.DropdownOption(key="RESOLVED", text="Çözüldü"),
            ft.DropdownOption(key="CLOSED", text="Kapatıldı"),
        ],
    )

    def _load() -> None:
        body.controls = [ui.loading_view("Arıza ve talepler yükleniyor...")]
        app.page.update()
        try:
            st = None if status_filter.value in (None, "", "ALL") else str(status_filter.value)
            tickets = app.api.list_tickets(status=st)
            _render(tickets)
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _open_create_ticket_dialog(_e: ft.ControlEvent) -> None:
        apartments = user.get("apartments") or []
        apt_dd = ft.Dropdown(
            label="Daire",
            value=str(apartments[0]["id"]) if apartments else None,
            options=[
                ft.DropdownOption(
                    key=str(a["id"]),
                    text=f"{a['block_name']} — Daire {a['number']}",
                )
                for a in apartments
            ],
        )
        cat_dd = ft.Dropdown(
            label="Kategori",
            value="Asansör",
            options=[
                ft.DropdownOption(key="Asansör", text="Asansör"),
                ft.DropdownOption(key="Elektrik / Aydınlatma", text="Elektrik / Aydınlatma"),
                ft.DropdownOption(key="Su Tesisatı", text="Su Tesisatı"),
                ft.DropdownOption(key="Temizlik / Bahçe", text="Temizlik / Bahçe"),
                ft.DropdownOption(key="Güvenlik / Kapı", text="Güvenlik / Kapı"),
                ft.DropdownOption(key="Diğer", text="Diğer"),
            ],
        )
        title_f = ft.TextField(label="Başlık", hint_text="Kısa özet yazın")
        desc_f = ft.TextField(
            label="Açıklama",
            hint_text="Sorunun konumunu ve detaylarını yazın",
            multiline=True,
            min_lines=3,
        )
        save_btn = ui.primary_button("Talebi Gönder", icon=ft.Icons.SEND, bgcolor=theme.SECONDARY)

        def _submit(_ev: ft.ControlEvent) -> None:
            if len((title_f.value or "").strip()) < 2 or len((desc_f.value or "").strip()) < 2:
                ui.show_snack(app.page, "Başlık ve açıklama alanları en az 2 karakter olmalıdır.", kind="warning")
                return
            save_btn.disabled = True
            app.page.update()
            try:
                apt_id = int(apt_dd.value) if apt_dd.value else None
                app.api.create_ticket(
                    str(cat_dd.value or "Diğer"),
                    title_f.value.strip(),
                    desc_f.value.strip(),
                    apartment_id=apt_id,
                )
                app.page.pop_dialog()
                ui.show_snack(app.page, "Arıza/talep kaydınız oluşturuldu.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        dlg_controls: list[ft.Control] = []
        if apartments:
            dlg_controls.append(apt_dd)
        dlg_controls.extend([cat_dd, title_f, desc_f])

        dlg = ft.AlertDialog(
            title=ft.Text("Yeni Arıza / Şikâyet Talebi"),
            scrollable=True,
            content=ft.Column(tight=True, spacing=10, width=330, controls=dlg_controls),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                save_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _open_update_ticket_dialog(ticket: dict[str, Any]) -> None:
        st_dd = ft.Dropdown(
            label="Yeni Durum",
            value=str(ticket.get("status", "OPEN")),
            options=[
                ft.DropdownOption(key="OPEN", text="Açık (OPEN)"),
                ft.DropdownOption(key="IN_PROGRESS", text="İşlemde (IN_PROGRESS)"),
                ft.DropdownOption(key="RESOLVED", text="Çözüldü (RESOLVED)"),
                ft.DropdownOption(key="CLOSED", text="Kapatıldı (CLOSED)"),
            ],
        )
        note_f = ft.TextField(
            label="Yönetici Notu",
            value=str(ticket.get("admin_note") or ""),
            multiline=True,
            min_lines=3,
        )
        save_btn = ui.primary_button("Güncelle", icon=ft.Icons.SAVE, bgcolor=theme.PRIMARY)

        def _submit(_ev: ft.ControlEvent) -> None:
            save_btn.disabled = True
            app.page.update()
            try:
                app.api.update_ticket(
                    int(ticket["id"]),
                    status=str(st_dd.value),
                    admin_note=(note_f.value or "").strip(),
                )
                app.page.pop_dialog()
                ui.show_snack(app.page, "Talep durumu güncellendi.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text(f"Talep #{ticket['id']} Güncelle"),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=10,
                width=330,
                controls=[
                    ft.Text(str(ticket.get("title", "")), size=14, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                    ft.Text(str(ticket.get("description", "")), size=12, color=theme.TEXT_MUTED),
                    st_dd,
                    note_f,
                ],
            ),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                save_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _render(tickets: list[dict[str, Any]]) -> None:
        controls: list[ft.Control] = [
            ui.section_header(
                "Arıza ve Talepler",
                "Kendi talepleriniz" if role == "RESIDENT" else "Tüm site talepleri ve durum yönetimi",
                action=ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda _e: _load()),
            )
        ]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        if role == "RESIDENT":
            controls.append(
                ui.primary_button(
                    "Yeni Talep Oluştur",
                    icon=ft.Icons.ADD_COMMENT_OUTLINED,
                    bgcolor=theme.SECONDARY,
                    expand=True,
                    on_click=_open_create_ticket_dialog,
                )
            )

        controls.append(
            ft.Row(
                spacing=8,
                controls=[
                    status_filter,
                    ui.secondary_button("Filtrele", icon=ft.Icons.FILTER_LIST, on_click=lambda _e: _load()),
                ],
            )
        )

        if not tickets:
            controls.append(ui.empty_view("Talep kaydı yok", "Seçilen durumda arıza veya şikâyet kaydı bulunmuyor."))
        else:
            for t in tickets:
                st = str(t.get("status", "OPEN"))
                card_items: list[ft.Control] = [
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                f"#{t['id']} • {t.get('category')}",
                                size=12,
                                weight=ft.FontWeight.W_600,
                                color=theme.SECONDARY,
                                expand=True,
                            ),
                            ui.status_badge(label_for(TICKET_STATUS_LABELS, st), st),
                        ],
                    ),
                    ft.Text(str(t.get("title", "")), size=14, weight=ft.FontWeight.BOLD, color=theme.PRIMARY),
                    ft.Text(str(t.get("description", "")), size=12, color=theme.TEXT_PRIMARY),
                    ft.Text(
                        f"{t.get('block_name')} D.{t.get('apartment_number')} • {t.get('resident_name')} • {format_iso_date_tr(t.get('created_at'))}",
                        size=11,
                        color=theme.TEXT_MUTED,
                    ),
                ]
                if t.get("admin_note"):
                    card_items.append(
                        ft.Container(
                            bgcolor=theme.INFO_BG,
                            border_radius=ft.BorderRadius.all(8),
                            padding=ft.Padding.all(8),
                            content=ft.Text(
                                f"Yönetici Notu: {t['admin_note']}",
                                size=12,
                                color=theme.INFO_FG,
                            ),
                        )
                    )
                if role == "ADMIN":
                    card_items.append(
                        ui.secondary_button(
                            "Durum / Not Güncelle",
                            icon=ft.Icons.EDIT_NOTE,
                            expand=True,
                            on_click=lambda _e, item=t: _open_update_ticket_dialog(item),
                        )
                    )
                controls.append(ui.info_card(ft.Column(spacing=6, controls=card_items), padding=12))

        body.controls = controls

    _load()
    return body
