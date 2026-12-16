"""Yönetici Blok, Daire ve Sakin Yönetimi ekranı (Geliştirici B)."""

from __future__ import annotations

from datetime import date
from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError
from ..utils import RELATION_LABELS, ROLE_LABELS, format_iso_date_tr, label_for


def build_daireler_screen(app: Any) -> ft.Control:
    user = app.api.current_user or {}
    role = str(user.get("role", "")).upper()
    if role != "ADMIN":
        return ui.empty_view(
            "Yetkisiz Ekran",
            "Daire ve sakin envanteri yalnızca site yöneticisi tarafından yönetilir.",
            icon=ft.Icons.LOCK_OUTLINE,
        )

    body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
    state: dict[str, Any] = {"blocks": [], "apartments": [], "users": []}

    def _load() -> None:
        body.controls = [ui.loading_view("Blok, daire ve sakin bilgileri yükleniyor...")]
        app.page.update()
        try:
            state["blocks"] = app.api.list_blocks()
            state["apartments"] = app.api.list_apartments()
            state["users"] = app.api.list_users()
            _render()
        except ApiError as exc:
            body.controls = [ui.error_view(exc.message, on_retry=_load)]
        app.page.update()

    def _open_new_block_dialog(_e: ft.ControlEvent) -> None:
        name_field = ft.TextField(label="Blok Adı", hint_text="Örn. C Blok", autofocus=True)
        save_btn = ui.primary_button("Kaydet", icon=ft.Icons.SAVE)

        def _submit(_ev: ft.ControlEvent) -> None:
            if not (name_field.value or "").strip():
                ui.show_snack(app.page, "Blok adı boş olamaz.", kind="warning")
                return
            save_btn.disabled = True
            app.page.update()
            try:
                app.api.create_block(name_field.value)
                app.page.pop_dialog()
                ui.show_snack(app.page, "Yeni blok oluşturuldu.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Yeni Blok Ekle"),
            scrollable=True,
            content=ft.Column(tight=True, spacing=10, controls=[name_field]),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                save_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _open_new_apartment_dialog(_e: ft.ControlEvent) -> None:
        if not state["blocks"]:
            ui.show_snack(app.page, "Önce en az bir blok ekleyin.", kind="warning")
            return
        block_dd = ft.Dropdown(
            label="Blok",
            value=str(state["blocks"][0]["id"]),
            options=[
                ft.DropdownOption(key=str(b["id"]), text=str(b["name"]))
                for b in state["blocks"]
            ],
        )
        num_field = ft.TextField(label="Daire No", hint_text="Örn. 5")
        floor_field = ft.TextField(
            label="Kat",
            value="1",
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        save_btn = ui.primary_button("Daire Ekle", icon=ft.Icons.ADD_HOME)

        def _submit(_ev: ft.ControlEvent) -> None:
            if not block_dd.value or not (num_field.value or "").strip():
                ui.show_snack(app.page, "Blok ve daire numarası zorunludur.", kind="warning")
                return
            try:
                floor_int = int((floor_field.value or "0").strip())
            except ValueError:
                ui.show_snack(app.page, "Kat bilgisi tam sayı olmalıdır.", kind="warning")
                return
            save_btn.disabled = True
            app.page.update()
            try:
                app.api.create_apartment(int(block_dd.value), num_field.value, floor_int)
                app.page.pop_dialog()
                ui.show_snack(app.page, "Yeni daire eklendi.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Yeni Daire Ekle"),
            scrollable=True,
            content=ft.Column(tight=True, spacing=10, controls=[block_dd, num_field, floor_field]),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                save_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _open_new_resident_dialog(_e: ft.ControlEvent) -> None:
        name_f = ft.TextField(label="Ad Soyad", hint_text="Örn. Zeynep Yılmaz")
        email_f = ft.TextField(label="E-posta", hint_text="sakin3@ornek.site", keyboard_type=ft.KeyboardType.EMAIL)
        pw_f = ft.TextField(
            label="Geçici Parola (en az 8 karakter)",
            password=True,
            can_reveal_password=True,
        )
        save_btn = ui.primary_button("Sakin Hesabı Oluştur", icon=ft.Icons.PERSON_ADD)

        def _submit(_ev: ft.ControlEvent) -> None:
            if not (name_f.value or "").strip() or not (email_f.value or "").strip() or len(pw_f.value or "") < 8:
                ui.show_snack(app.page, "Ad soyad, e-posta ve en az 8 karakterlik parola zorunludur.", kind="warning")
                return
            save_btn.disabled = True
            app.page.update()
            try:
                app.api.create_resident_user(name_f.value, email_f.value, pw_f.value)
                app.page.pop_dialog()
                ui.show_snack(app.page, "Yeni site sakini hesabı oluşturuldu.", kind="success")
                _load()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                save_btn.disabled = False
                app.page.update()

        save_btn.on_click = _submit
        dlg = ft.AlertDialog(
            title=ft.Text("Yeni Site Sakini Hesabı"),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.Text(
                        "Yeni hesap sunucuda otomatik olarak Site Sakini (RESIDENT) rolüyle açılır.",
                        size=12,
                        color=theme.TEXT_MUTED,
                    ),
                    name_f,
                    email_f,
                    pw_f,
                ],
            ),
            actions=[
                ft.TextButton(content="Vazgeç", on_click=lambda _ev: app.page.pop_dialog()),
                save_btn,
            ],
        )
        app.page.show_dialog(dlg)

    def _open_residents_modal(apt: dict[str, Any]) -> None:
        apt_id = int(apt["id"])
        relations_col = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, height=220)
        resident_users = [u for u in state["users"] if u.get("role") == "RESIDENT" and u.get("active")]

        user_dd = ft.Dropdown(
            label="Sakin Seçin",
            value=str(resident_users[0]["id"]) if resident_users else None,
            options=[
                ft.DropdownOption(
                    key=str(u["id"]),
                    text=f"{u['ad_soyad']} ({u['email']})",
                )
                for u in resident_users
            ],
        )
        rel_dd = ft.Dropdown(
            label="İlişki Türü",
            value="OWNER",
            options=[
                ft.DropdownOption(key="OWNER", text="Malik (OWNER)"),
                ft.DropdownOption(key="TENANT", text="Kiracı (TENANT)"),
            ],
        )
        start_f = ft.TextField(label="Başlangıç (YYYY-MM-DD)", value=date.today().isoformat())
        assign_btn = ui.primary_button("Daireye Bağla", icon=ft.Icons.LINK, bgcolor=theme.SECONDARY)

        def _refresh_relations() -> None:
            try:
                rels = app.api.list_apartment_residents(apt_id)
            except ApiError as exc:
                relations_col.controls = [ft.Text(exc.message, color=theme.DANGER_FG, size=12)]
                app.page.update()
                return

            if not rels:
                relations_col.controls = [
                    ft.Text("Bu daireye bağlı sakin kaydı yok.", size=12, color=theme.TEXT_MUTED)
                ]
            else:
                cards: list[ft.Control] = []
                for r in rels:
                    is_active = r.get("end_date") is None

                    def _close_rel(_ev: ft.ControlEvent, rid: int = int(r["id"])) -> None:
                        try:
                            app.api.close_resident_relation(apt_id, rid, date.today().isoformat())
                            ui.show_snack(app.page, "İlişki sonlandırıldı (geçmiş korundu).", kind="success")
                            _refresh_relations()
                        except ApiError as exc:
                            ui.show_snack(app.page, exc.message, kind="error")

                    cards.append(
                        ui.info_card(
                            ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(
                                                f"{r.get('user_ad_soyad')} ({label_for(RELATION_LABELS, r.get('relation_type'))})",
                                                size=13,
                                                weight=ft.FontWeight.W_600,
                                                expand=True,
                                            ),
                                            ui.status_badge("Aktif" if is_active else "Geçmiş", "ACTIVE" if is_active else "CLOSED"),
                                        ],
                                    ),
                                    ft.Text(
                                        f"Başlangıç: {format_iso_date_tr(r.get('start_date'))}"
                                        + (f" • Bitiş: {format_iso_date_tr(r.get('end_date'))}" if not is_active else ""),
                                        size=11,
                                        color=theme.TEXT_MUTED,
                                    ),
                                    *(
                                        [
                                            ft.TextButton(
                                                content="İlişkiyi Bugün Kapat",
                                                icon=ft.Icons.LINK_OFF,
                                                on_click=_close_rel,
                                            )
                                        ]
                                        if is_active
                                        else []
                                    ),
                                ],
                            ),
                            padding=10,
                        )
                    )
                relations_col.controls = cards
            app.page.update()

        def _assign(_ev: ft.ControlEvent) -> None:
            if not user_dd.value or not rel_dd.value or not (start_f.value or "").strip():
                ui.show_snack(app.page, "Tüm alanları doldurun.", kind="warning")
                return
            assign_btn.disabled = True
            app.page.update()
            try:
                app.api.assign_resident(apt_id, int(user_dd.value), rel_dd.value, start_f.value.strip())
                ui.show_snack(app.page, "Sakin daireye bağlandı.", kind="success")
                _refresh_relations()
            except ApiError as exc:
                ui.show_snack(app.page, exc.message, kind="error")
            finally:
                assign_btn.disabled = False
                app.page.update()

        assign_btn.on_click = _assign
        _refresh_relations()

        dlg = ft.AlertDialog(
            title=ft.Text(f"{apt['block_name']} — Daire {apt['number']} Sakinleri"),
            scrollable=True,
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    relations_col,
                    ft.Divider(height=1),
                    ft.Text("Yeni Sakin Bağla", size=13, weight=ft.FontWeight.W_600, color=theme.PRIMARY),
                    user_dd,
                    rel_dd,
                    start_f,
                    assign_btn,
                ],
            ),
            actions=[
                ft.TextButton(content="Kapat", on_click=lambda _ev: app.page.pop_dialog()),
            ],
        )
        app.page.show_dialog(dlg)

    def _toggle_apartment(apt: dict[str, Any]) -> None:
        try:
            app.api.update_apartment_status(int(apt["id"]), not bool(apt.get("active", True)))
            ui.show_snack(app.page, "Daire durumu güncellendi.", kind="success")
            _load()
        except ApiError as exc:
            ui.show_snack(app.page, exc.message, kind="error")

    def _render() -> None:
        controls: list[ft.Control] = [
            ui.section_header(
                "Blok, Daire ve Sakinler",
                f"{len(state['blocks'])} blok • {len(state['apartments'])} daire • {len(state['users'])} kullanıcı",
                action=ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda _e: _load()),
            ),
        ]
        if app.api.demo_mode:
            controls.append(ui.demo_banner())

        controls.append(
            ft.Row(
                spacing=8,
                controls=[
                    ui.primary_button("Blok Ekle", icon=ft.Icons.DOMAIN_ADD, expand=True, on_click=_open_new_block_dialog),
                    ui.primary_button("Daire Ekle", icon=ft.Icons.ADD_HOME, bgcolor=theme.SECONDARY, expand=True, on_click=_open_new_apartment_dialog),
                ],
            )
        )
        controls.append(
            ui.secondary_button(
                "Yeni Sakin Hesabı Oluştur",
                icon=ft.Icons.PERSON_ADD_ALT_1,
                expand=True,
                on_click=_open_new_resident_dialog,
            )
        )

        controls.append(ui.section_header("Daire Listesi"))
        if not state["apartments"]:
            controls.append(ui.empty_view("Daire bulunamadı", "Yukarıdaki butonlardan blok ve daire ekleyebilirsiniz."))
        else:
            for apt in state["apartments"]:
                is_active = bool(apt.get("active", True))
                controls.append(
                    ui.info_card(
                        ft.Column(
                            spacing=8,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(
                                            f"{apt['block_name']} — Daire {apt['number']} (Kat {apt['floor']})",
                                            size=14,
                                            weight=ft.FontWeight.W_600,
                                            color=theme.PRIMARY,
                                            expand=True,
                                        ),
                                        ui.status_badge("Aktif" if is_active else "Pasif", "ACTIVE" if is_active else "REVOKED"),
                                    ],
                                ),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        ui.secondary_button(
                                            "Sakinler",
                                            icon=ft.Icons.PEOPLE_OUTLINE,
                                            expand=True,
                                            on_click=lambda _e, a=apt: _open_residents_modal(a),
                                        ),
                                        ft.TextButton(
                                            content="Pasif Yap" if is_active else "Aktif Yap",
                                            on_click=lambda _e, a=apt: _toggle_apartment(a),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        padding=12,
                    )
                )

        controls.append(ui.section_header("Kayıtlı Kullanıcılar"))
        for u in state["users"]:
            controls.append(
                ui.info_card(
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(str(u.get("ad_soyad", "")), size=14, weight=ft.FontWeight.W_600),
                                    ft.Text(str(u.get("email", "")), size=12, color=theme.TEXT_MUTED),
                                ],
                            ),
                            ui.status_badge(label_for(ROLE_LABELS, u.get("role")), "ACTIVE" if u.get("active") else "REVOKED"),
                        ],
                    ),
                    padding=10,
                )
            )

        body.controls = controls

    _load()
    return body
