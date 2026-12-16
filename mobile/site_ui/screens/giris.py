"""2026 Mimari Görselli ve Özgün Logolu Giriş Ekranı (Geliştirici B).

- Üstte kenardan kenara gece mimarisi kahraman görseli (`assets/login_hero.jpg`) ve
  yumuşak derin lacivert geçiş.
- Özgün geometrik uygulama logosu (`assets/app_logo.jpg`) ve editoryal tipografi.
- Buzlu arduvaz cam giriş paneli, özel yuvarlatılmış koyu giriş alanları ve ışıklı
  buz-turkuaz imza giriş butonu.
- Sunucu ayarları kalabalık yaratmamak için sade bir alt/modal pencerede açılır.
"""

from __future__ import annotations

from typing import Any

import flet as ft

from .. import components as ui
from .. import theme
from ..api_client import ApiError, SiteApiClient
from ..utils import validate_and_normalize_api_url


def _dark_pill_input(
    *,
    hint_text: str,
    icon: ft.IconData,
    password: bool = False,
    keyboard_type: ft.KeyboardType = ft.KeyboardType.TEXT,
    value: str = "",
) -> ft.TextField:
    return ft.TextField(
        value=value,
        hint_text=hint_text,
        hint_style=ft.TextStyle(color=theme.TEXT_MUTED, size=13),
        text_style=ft.TextStyle(color=theme.PRIMARY, size=13.5, weight=ft.FontWeight.W_500),
        prefix_icon=icon,
        password=password,
        can_reveal_password=password,
        keyboard_type=keyboard_type,
        border=ft.InputBorder.OUTLINE,
        filled=True,
        fill_color=theme.NAVY_DEEP,
        border_color=theme.BORDER_SUBTLE,
        focused_border_color=theme.ICE_TURQUOISE,
        cursor_color=theme.ICE_TURQUOISE,
        content_padding=ft.Padding.symmetric(horizontal=14, vertical=15),
        expand=True,
    )


def build_giris_screen(app: Any) -> ft.Control:
    email_field = _dark_pill_input(
        hint_text="E-posta adresiniz",
        icon=ft.Icons.ALTERNATE_EMAIL_ROUNDED,
        keyboard_type=ft.KeyboardType.EMAIL,
    )
    password_field = _dark_pill_input(
        hint_text="Parolanız",
        icon=ft.Icons.LOCK_OUTLINE_ROUNDED,
        password=True,
    )

    status_text = ft.Text("", size=12, color=theme.TEXT_MUTED, visible=False)
    demo_warn = ui.demo_banner()
    demo_warn.visible = app.api.demo_mode

    def _short_host(url: str) -> str:
        clean = url.replace("http://", "").replace("https://", "")
        return clean.split("/")[0] if "/" in clean else clean

    server_badge_text = ft.Text(
        "DEMO Modu" if app.api.demo_mode else _short_host(app.api.base_url),
        size=11,
        color=theme.WARNING_FG if app.api.demo_mode else theme.TEXT_MUTED,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    login_btn = ft.Container(
        height=52,
        border_radius=ft.BorderRadius.all(18),
        bgcolor=theme.ICE_TURQUOISE,
        alignment=ft.Alignment.CENTER,
        ink=True,
        shadow=[
            ft.BoxShadow(
                blur_radius=16,
                spread_radius=0,
                color="#33B4DFDD",
                offset=ft.Offset(0, 6),
            )
        ],
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Text(
                    "Giriş Yap",
                    size=15,
                    weight=ft.FontWeight.W_700,
                    color=theme.TEXT_ON_ICE,
                ),
                ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=18, color=theme.TEXT_ON_ICE),
            ],
        ),
    )

    busy_state = {"loading": False}

    def _set_busy(is_busy: bool) -> None:
        busy_state["loading"] = is_busy
        login_btn.opacity = 0.6 if is_busy else 1.0
        login_btn.disabled = is_busy

    def _on_login(_e: ft.ControlEvent | None = None) -> None:
        if busy_state["loading"]:
            return
        email = (email_field.value or "").strip()
        password = password_field.value or ""
        if not email or not password:
            ui.show_snack(app.page, "Lütfen e-posta ve parola alanlarını doldurun.", kind="warning")
            return

        _set_busy(True)
        status_text.value = "Oturum doğrulanıyor..."
        status_text.color = theme.ICE_TURQUOISE
        status_text.visible = True
        app.page.update()

        try:
            app.api.login(email, password)
            app.on_login_success()
        except ApiError as exc:
            status_text.value = exc.message
            status_text.color = theme.DANGER_FG
            status_text.visible = True
            ui.show_snack(app.page, exc.message, kind="error")
        finally:
            _set_busy(False)
            app.page.update()

    login_btn.on_click = _on_login
    password_field.on_submit = _on_login

    def _open_server_settings(_e: ft.ControlEvent) -> None:
        url_f = _dark_pill_input(
            hint_text="http://127.0.0.1:8000/api/v1",
            icon=ft.Icons.CLOUD_OUTLINED,
            value=app.api.base_url,
        )
        demo_sw = ft.Switch(
            value=app.api.demo_mode,
            active_color=theme.WARNING_FG,
        )
        demo_row = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Text(
                            "Çevrimdışı DEMO Modu",
                            size=13,
                            weight=ft.FontWeight.W_600,
                            color=theme.PRIMARY,
                        ),
                        ft.Text(
                            "Yalnız geliştirme testi için",
                            size=11,
                            color=theme.TEXT_MUTED,
                        ),
                    ],
                ),
                demo_sw,
            ],
        )
        probe_lbl = ft.Text("", size=11.5, color=theme.TEXT_MUTED)

        def _test_conn(_ev: ft.ControlEvent) -> None:
            raw = (url_f.value or "").strip()
            if not bool(demo_sw.value):
                try:
                    candidate_url = validate_and_normalize_api_url(raw)
                except ValueError as err:
                    probe_lbl.value = str(err)
                    probe_lbl.color = theme.DANGER_FG
                    app.page.update()
                    return
            else:
                candidate_url = app.api.base_url

            # Yalnızca geçici istemci ile test et; kayıtlı sunucu adresini değiştirme
            probe_client = SiteApiClient(
                base_url=candidate_url,
                demo_mode=bool(demo_sw.value),
            )
            try:
                res = probe_client.health()
                probe_lbl.value = f"Bağlantı başarılı: {res.get('status', 'ok')}"
                probe_lbl.color = theme.SUCCESS_FG
            except ApiError as exc:
                probe_lbl.value = exc.message
                probe_lbl.color = theme.DANGER_FG
            app.page.update()

        def _save(_ev: ft.ControlEvent) -> None:
            raw = (url_f.value or "").strip()
            try:
                saved_ok, normalized = app.save_api_base_url(raw)
            except ValueError as err:
                probe_lbl.value = str(err)
                probe_lbl.color = theme.DANGER_FG
                app.page.update()
                ui.show_snack(app.page, str(err), kind="warning")
                return

            url_f.value = normalized
            app.api.demo_mode = bool(demo_sw.value)
            demo_warn.visible = app.api.demo_mode
            server_badge_text.value = (
                "DEMO Modu"
                if app.api.demo_mode
                else _short_host(app.api.base_url)
            )
            server_badge_text.color = theme.WARNING_FG if app.api.demo_mode else theme.TEXT_MUTED
            app.page.pop_dialog()
            app.page.update()
            if saved_ok:
                ui.show_snack(app.page, "Sunucu adresi kalıcı olarak kaydedildi.", kind="success")
            else:
                ui.show_snack(
                    app.page,
                    "Adres bu oturum için uygulandı ancak cihaza kalıcı olarak kaydedilemedi.",
                    kind="warning",
                )

        dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE,
            scrollable=True,
            title=ft.Text(
                "Sunucu & Bağlantı",
                size=18,
                font_family=theme.FONT_DISPLAY,
                weight=ft.FontWeight.W_700,
                color=theme.PRIMARY,
            ),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        "Merkezi FastAPI sunucusunun adresini buradan yapılandırabilirsiniz. "
                        "Android telefonda bilgisayarın yerel IP adresi girilmelidir.",
                        size=12,
                        color=theme.TEXT_SECONDARY,
                    ),
                    ft.Row(controls=[url_f]),
                    ft.Row(
                        controls=[
                            ui.secondary_button(
                                "Bağlantıyı Test Et",
                                icon=ft.Icons.HEALTH_AND_SAFETY_OUTLINED,
                                expand=True,
                                on_click=_test_conn,
                            ),
                        ],
                    ),
                    probe_lbl,
                    ft.Divider(height=1, color=theme.BORDER_SUBTLE),
                    demo_row,
                ],
            ),
            actions=[
                ft.TextButton(
                    content="İptal",
                    on_click=lambda _ev: app.page.pop_dialog(),
                    style=ft.ButtonStyle(color=theme.TEXT_MUTED),
                ),
                ui.primary_button("Kaydet", on_click=_save),
            ],
        )
        app.page.show_dialog(dlg)

    # Kenardan kenara gece mimarisi kahraman alanı + özgün logo & editoryal başlık
    architectural_hero = ft.Stack(
        height=264,
        controls=[
            ft.Image(
                src="login_hero.jpg",
                width=440,
                height=264,
                fit=ft.BoxFit.COVER,
            ),
            # Alt kısma doğru pürüzsüz derin lacivert erime
            ft.Container(
                expand=True,
                height=264,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_CENTER,
                    end=ft.Alignment.BOTTOM_CENTER,
                    colors=[
                        "#261B1F22",
                        "#5C1B1F22",
                        "#D41B1F22",
                        "#FF1B1F22",
                    ],
                    stops=[0.0, 0.45, 0.80, 1.0],
                ),
            ),
            # Üst sağda minimal canlı bağlantı göstergesi
            ft.Container(
                top=14,
                right=16,
                bgcolor="#A6181C1F",
                border=ft.Border.all(1, "#44BDDCE0"),
                border_radius=ft.BorderRadius.all(20),
                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                ink=True,
                on_click=_open_server_settings,
                content=ft.Row(
                    tight=True,
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=7,
                            height=7,
                            border_radius=ft.BorderRadius.all(4),
                            bgcolor=theme.WARNING_FG if app.api.demo_mode else theme.SUCCESS_FG,
                        ),
                        ft.Text(
                            "Sunucu",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color=theme.PRIMARY,
                        ),
                        ft.Icon(ft.Icons.TUNE_ROUNDED, size=13, color=theme.ICE_TURQUOISE),
                    ],
                ),
            ),
            # Sol altta özgün logo + editoryal marka başlığı
            ft.Container(
                left=18,
                right=18,
                bottom=12,
                content=ft.Row(
                    spacing=14,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=54,
                            height=54,
                            border_radius=ft.BorderRadius.all(16),
                            border=ft.Border.all(1.2, "#4DB4DFDD"),
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                            shadow=theme.CARD_SHADOW,
                            content=ft.Image(
                                src="app_logo.jpg",
                                width=54,
                                height=54,
                                fit=ft.BoxFit.COVER,
                            ),
                        ),
                        ft.Column(
                            spacing=2,
                            expand=True,
                            controls=[
                                ft.Text(
                                    "Site Yönetim",
                                    size=26,
                                    font_family=theme.FONT_DISPLAY,
                                    weight=ft.FontWeight.W_700,
                                    color=theme.PRIMARY,
                                ),
                                ft.Text(
                                    "Konut Finans & Yaşam Platformu",
                                    size=12,
                                    color=theme.ICE_TURQUOISE,
                                    weight=ft.FontWeight.W_500,
                                ),
                            ],
                        ),
                    ],
                ),
            ),
        ],
    )

    # Buzlu cam giriş formu
    login_sheet = ft.Container(
        bgcolor=theme.SURFACE,
        border=ft.Border.all(1, theme.BORDER),
        border_radius=ft.BorderRadius.all(26),
        padding=ft.Padding.all(20),
        shadow=theme.CARD_SHADOW,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#434B51", "#31383D"],
        ),
        content=ft.Column(
            spacing=13,
            controls=[
                ft.Column(
                    spacing=3,
                    controls=[
                        ft.Text(
                            "Hesabınıza erişin",
                            size=17,
                            weight=ft.FontWeight.W_700,
                            color=theme.PRIMARY,
                        ),
                        ft.Text(
                            "Yönetici, site sakini veya denetçi oturumu açın",
                            size=12,
                            color=theme.TEXT_MUTED,
                        ),
                    ],
                ),
                ft.Row(controls=[email_field]),
                ft.Row(controls=[password_field]),
                login_btn,
                *(
                    [status_text]
                    if True
                    else []
                ),
            ],
        ),
    )

    # Alt minimal yardımcı karolar (QR Doğrulama + Bağlantı)
    bottom_tools = ft.Row(
        spacing=8,
        controls=[
            ft.Container(
                expand=True,
                bgcolor=theme.SURFACE,
                border=ft.Border.all(1, theme.BORDER),
                border_radius=ft.BorderRadius.all(18),
                padding=ft.Padding.symmetric(horizontal=10, vertical=12),
                ink=True,
                on_click=lambda _e: app.open_public_verify(),
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=32,
                            height=32,
                            border_radius=ft.BorderRadius.all(10),
                            bgcolor=theme.SECONDARY_SOFT,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(ft.Icons.QR_CODE_2, size=17, color=theme.ICE_TURQUOISE),
                        ),
                        ft.Column(
                            spacing=1,
                            expand=True,
                            controls=[
                                ft.Text("QR Doğrula", size=12, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
                                ft.Text("Makbuz sorgu", size=10, color=theme.TEXT_MUTED),
                            ],
                        ),
                    ],
                ),
            ),
            ft.Container(
                expand=True,
                bgcolor=theme.SURFACE,
                border=ft.Border.all(1, theme.BORDER),
                border_radius=ft.BorderRadius.all(18),
                padding=ft.Padding.symmetric(horizontal=10, vertical=12),
                ink=True,
                on_click=_open_server_settings,
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=32,
                            height=32,
                            border_radius=ft.BorderRadius.all(10),
                            bgcolor=theme.SURFACE_ALT,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(ft.Icons.DNS_OUTLINED, size=16, color=theme.TEXT_SECONDARY),
                        ),
                        ft.Column(
                            spacing=1,
                            expand=True,
                            controls=[
                                ft.Text("API Adresi", size=12, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
                                server_badge_text,
                            ],
                        ),
                    ],
                ),
            ),
        ],
    )

    body_content = ft.Container(
        padding=ft.Padding.only(left=16, right=16, top=6, bottom=18),
        content=ft.Column(
            spacing=12,
            controls=[
                demo_warn,
                login_sheet,
                bottom_tools,
            ],
        ),
    )

    return ft.Column(
        spacing=0,
        scroll=ft.ScrollMode.HIDDEN,
        expand=True,
        controls=[
            architectural_hero,
            body_content,
        ],
    )
