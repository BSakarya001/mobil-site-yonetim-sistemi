"""2026 Mimari Arduvaz-Lacivert & Buz-Turkuaz Özel Bileşen Kütüphanesi (Geliştirici B).

Hazır Material görünümü yerine özel buzlu cam yüzeyler, ışıklı buz-turkuaz grafikler,
kompakt bento KPI karoları ve yüksek kontrastlı aksiyon kontrolleri sunar.
"""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from . import theme
from .utils import format_iso_date_tr, format_kurus_tl

SHORT_MONTHS_TR: dict[str, str] = {
    "01": "Oca",
    "02": "Şub",
    "03": "Mar",
    "04": "Nis",
    "05": "May",
    "06": "Haz",
    "07": "Tem",
    "08": "Ağu",
    "09": "Eyl",
    "10": "Eki",
    "11": "Kas",
    "12": "Ara",
}


def _short_month_label(ym: str) -> str:
    parts = str(ym or "").split("-")
    if len(parts) == 2 and parts[1] in SHORT_MONTHS_TR:
        return SHORT_MONTHS_TR[parts[1]]
    return str(ym)[-5:]


def initials_of(name: str | None) -> str:
    parts = [p for p in str(name or "").strip().split() if p]
    if not parts:
        return "SY"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return f"{parts[0][0]}{parts[-1][0]}".upper()


def show_snack(page: ft.Page, message: str, *, kind: str = "info") -> None:
    """Alt bildirim çubuğunu koyu mimari estetikle gösterir."""
    bg = "#32393E"
    fg = theme.PRIMARY
    if kind == "success":
        bg = "#1E3F38"
        fg = "#A6F4DE"
    elif kind == "error":
        bg = "#4A2329"
        fg = "#FFD2D5"
    elif kind == "warning":
        bg = "#47371D"
        fg = "#FDE0B6"

    snack = ft.SnackBar(
        content=ft.Text(message, color=fg, size=12.5, weight=ft.FontWeight.W_500),
        bgcolor=bg,
        behavior=ft.SnackBarBehavior.FLOATING,
        duration=2600,
        shape=ft.RoundedRectangleBorder(radius=14),
        show_close_icon=True,
        close_icon_color=fg,
    )
    page.show_dialog(snack)


def status_badge(label: str, status_code: str) -> ft.Container:
    """Karanlık zemine uyarlanmış, ikon + metin içeren zarif durum kapsülü."""
    bg, fg, icon = theme.status_style(status_code)
    return ft.Container(
        bgcolor=bg,
        border_radius=ft.BorderRadius.all(20),
        padding=ft.Padding.symmetric(horizontal=9, vertical=4),
        content=ft.Row(
            tight=True,
            spacing=4,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=13, color=fg),
                ft.Text(label, size=11, weight=ft.FontWeight.W_600, color=fg),
            ],
        ),
    )


def demo_banner() -> ft.Container:
    """DEMO (çevrimdışı mock) modu aktifken açık uyarı şeridi."""
    return ft.Container(
        bgcolor=theme.WARNING_BG,
        border=ft.Border.all(1, "#6C4E22"),
        border_radius=ft.BorderRadius.all(14),
        padding=ft.Padding.symmetric(horizontal=12, vertical=9),
        content=ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.SCIENCE_OUTLINED, size=17, color=theme.WARNING_FG),
                ft.Text(
                    "DEMO MODU — Çevrimdışı yapay veriler gösteriliyor.",
                    size=11.5,
                    weight=ft.FontWeight.W_600,
                    color=theme.WARNING_FG,
                    expand=True,
                ),
            ],
        ),
    )


def section_header(
    title: str,
    subtitle: str | None = None,
    action: ft.Control | None = None,
) -> ft.Control:
    """Editoryal bölüm başlığı satırı."""
    text_col = ft.Column(
        spacing=2,
        expand=True,
        controls=[
            ft.Text(title, size=15.5, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
            *(
                [ft.Text(subtitle, size=11.5, color=theme.TEXT_MUTED)]
                if subtitle
                else []
            ),
        ],
    )
    controls: list[ft.Control] = [text_col]
    if action is not None:
        controls.append(action)
    return ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=controls,
    )


def info_card(
    content: ft.Control,
    *,
    padding: int = 16,
    bgcolor: str = theme.SURFACE,
    border_color: str = theme.BORDER,
    elevated: bool = True,
) -> ft.Container:
    """Buzlu arduvaz yüzeyli, ince çerçeveli özel kart."""
    return ft.Container(
        bgcolor=bgcolor,
        border=ft.Border.all(1, border_color),
        border_radius=ft.BorderRadius.all(20),
        padding=ft.Padding.all(padding),
        shadow=theme.CARD_SHADOW if elevated else None,
        content=content,
    )


def metric_card(
    title: str,
    value: str,
    *,
    icon: ft.IconData,
    accent: str = theme.ICE_TURQUOISE,
    subtitle: str | None = None,
) -> ft.Container:
    """Buzlu arduvaz KPI kartı (diğer ekranlarla uyumlu)."""
    controls: list[ft.Control] = [
        ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    width=30,
                    height=30,
                    border_radius=ft.BorderRadius.all(10),
                    bgcolor=theme.SURFACE_ALT,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(icon, size=16, color=accent),
                ),
                ft.Text(
                    title,
                    size=11.5,
                    color=theme.TEXT_MUTED,
                    expand=True,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        ),
        ft.Text(
            value,
            size=16.5,
            weight=ft.FontWeight.W_700,
            color=theme.PRIMARY,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        ),
    ]
    if subtitle:
        controls.append(
            ft.Text(subtitle, size=11, color=theme.TEXT_MUTED, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        )

    return ft.Container(
        bgcolor=theme.SURFACE,
        border=ft.Border.all(1, theme.BORDER),
        border_radius=ft.BorderRadius.all(20),
        padding=ft.Padding.all(14),
        shadow=theme.CARD_SHADOW,
        expand=True,
        content=ft.Column(spacing=7, controls=controls),
    )


def hero_chart_card(
    *,
    eyebrow: str,
    main_value: str,
    inline_caption: str,
    monthly_items: list[dict[str, Any]],
    fallback_income_kurus: int = 0,
    fallback_expense_kurus: int = 0,
    left_label: str = "Gelir",
    right_label: str = "Gider",
    on_action_click: Callable | None = None,
    action_icon: ft.IconData = ft.Icons.CALENDAR_MONTH_OUTLINED,
    action_tooltip: str = "Finans Detayı",
) -> ft.Container:
    """Referans konseptteki ana finansal hero kartı:
    Buzlu arduvaz yüzeyin içinde doğrudan entegre ışıklı buz-turkuaz yuvarlatılmış sütun grafiği.
    Yalnızca gerçek API verileriyle çizilir; uydurma ay eklenmez.
    - 3+ ay varsa çoklu ay sütun grafiği,
    - 1–2 ay varsa o ayların gerçek Gelir vs Gider ikili karşılaştırma sütunları gösterilir.
    """
    recent = list(monthly_items or [])[-6:]

    header_row = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Text(
                eyebrow,
                size=13,
                weight=ft.FontWeight.W_500,
                color=theme.TEXT_SECONDARY,
            ),
            *(
                [
                    ft.Container(
                        width=34,
                        height=34,
                        border_radius=ft.BorderRadius.all(11),
                        bgcolor=theme.SURFACE_ELEVATED,
                        border=ft.Border.all(1, theme.BORDER),
                        alignment=ft.Alignment.CENTER,
                        tooltip=action_tooltip,
                        ink=True,
                        on_click=on_action_click,
                        content=ft.Icon(action_icon, size=17, color=theme.ICE_TURQUOISE),
                    )
                ]
                if on_action_click
                else []
            ),
        ],
    )

    amount_row = ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.END,
        spacing=10,
        wrap=True,
        controls=[
            ft.Text(
                main_value,
                size=28,
                weight=ft.FontWeight.W_700,
                color=theme.PRIMARY,
            ),
            ft.Container(
                padding=ft.Padding.only(bottom=4),
                content=ft.Text(
                    inline_caption,
                    size=11.5,
                    color=theme.TEXT_MUTED,
                ),
            ),
        ],
    )

    if len(recent) >= 3:
        max_val = max(
            [max(int(m.get("income_kurus", 0)), int(m.get("expense_kurus", 0))) for m in recent]
            or [1]
        )
        max_val = max(max_val, 1)
        max_h = 108.0

        bars: list[ft.Control] = []
        for idx, item in enumerate(recent):
            inc = int(item.get("income_kurus", 0))
            exp = int(item.get("expense_kurus", 0))
            net = int(item.get("net_kurus", inc - exp))
            primary_val = inc if inc > 0 else exp
            bar_h = max(36.0, (primary_val / max_val) * max_h)
            month_lbl = _short_month_label(str(item.get("month", "")))
            is_latest = idx == len(recent) - 1

            bar_bg = theme.ICE_TURQUOISE_LIGHT if is_latest else theme.ICE_TURQUOISE
            bar_col = ft.Container(
                expand=True,
                height=max_h + 6,
                alignment=ft.Alignment.BOTTOM_CENTER,
                tooltip=f"{item.get('month')}\n{left_label}: {format_kurus_tl(inc)}\n{right_label}: {format_kurus_tl(exp)}\nNet: {format_kurus_tl(net)}",
                content=ft.Container(
                    height=bar_h,
                    expand=True,
                    bgcolor=bar_bg if inc >= exp else "#94B8C4",
                    border_radius=ft.BorderRadius.all(13),
                    padding=ft.Padding.only(bottom=8, top=6, left=4, right=4),
                    alignment=ft.Alignment.BOTTOM_CENTER,
                    content=ft.Text(
                        month_lbl,
                        size=11,
                        weight=ft.FontWeight.W_700,
                        color=theme.TEXT_ON_ICE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ),
            )
            bars.append(bar_col)

        chart_area: ft.Control = ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.END,
                    controls=bars,
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    wrap=True,
                    spacing=8,
                    run_spacing=4,
                    controls=[
                        ft.Text(
                            f"{left_label}: {format_kurus_tl(fallback_income_kurus)}",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color=theme.SUCCESS_FG,
                        ),
                        ft.Text(
                            f"{right_label}: {format_kurus_tl(fallback_expense_kurus)}",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color=theme.DANGER_FG,
                        ),
                    ],
                ),
            ],
        )
    elif 1 <= len(recent) <= 2:
        # 1–2 gerçek ay varsa küçük ekranlarda (320-360 dp) tutar kesilmesini önlemek için
        # ay kartları alt alta yerleştirilir; her ay kendi tam genişliğinde Gelir/Gider çubuklarını gösterir.
        max_val = max(
            [max(int(m.get("income_kurus", 0)), int(m.get("expense_kurus", 0))) for m in recent]
            or [1]
        )
        max_val = max(max_val, 1)
        max_h = 68.0

        month_groups: list[ft.Control] = []
        for item in recent:
            inc = int(item.get("income_kurus", 0))
            exp = int(item.get("expense_kurus", 0))
            net = int(item.get("net_kurus", inc - exp))
            inc_h = max(30.0, (inc / max_val) * max_h) if inc > 0 else 28.0
            exp_h = max(30.0, (exp / max_val) * max_h) if exp > 0 else 28.0
            m_lbl = f"{_short_month_label(str(item.get('month', '')))} {str(item.get('month', ''))[:4]}"

            month_groups.append(
                ft.Container(
                    bgcolor=theme.SURFACE_ALT,
                    border=ft.Border.all(1, theme.BORDER_SUBTLE),
                    border_radius=ft.BorderRadius.all(16),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                    tooltip=f"{item.get('month')}\n{left_label}: {format_kurus_tl(inc)}\n{right_label}: {format_kurus_tl(exp)}\nNet: {format_kurus_tl(net)}",
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=8,
                                controls=[
                                    ft.Text(
                                        m_lbl,
                                        size=12,
                                        weight=ft.FontWeight.W_700,
                                        color=theme.TEXT_SECONDARY,
                                    ),
                                    ft.Text(
                                        f"Net {format_kurus_tl(net)}",
                                        size=11.5,
                                        weight=ft.FontWeight.W_600,
                                        color=theme.SUCCESS_FG if net >= 0 else theme.DANGER_FG,
                                        text_align=ft.TextAlign.RIGHT,
                                        expand=True,
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=10,
                                vertical_alignment=ft.CrossAxisAlignment.END,
                                controls=[
                                    ft.Container(
                                        expand=True,
                                        alignment=ft.Alignment.BOTTOM_CENTER,
                                        content=ft.Column(
                                            alignment=ft.MainAxisAlignment.END,
                                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                            spacing=4,
                                            controls=[
                                                ft.Text(
                                                    format_kurus_tl(inc),
                                                    size=11,
                                                    weight=ft.FontWeight.W_600,
                                                    color=theme.ICE_TURQUOISE_LIGHT,
                                                    text_align=ft.TextAlign.CENTER,
                                                ),
                                                ft.Container(
                                                    height=inc_h,
                                                    bgcolor=theme.ICE_TURQUOISE,
                                                    border_radius=ft.BorderRadius.all(12),
                                                    padding=ft.Padding.only(bottom=6, left=4, right=4),
                                                    alignment=ft.Alignment.BOTTOM_CENTER,
                                                    content=ft.Text(
                                                        left_label,
                                                        size=11,
                                                        weight=ft.FontWeight.W_700,
                                                        color=theme.TEXT_ON_ICE,
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ),
                                    ft.Container(
                                        expand=True,
                                        alignment=ft.Alignment.BOTTOM_CENTER,
                                        content=ft.Column(
                                            alignment=ft.MainAxisAlignment.END,
                                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                            spacing=4,
                                            controls=[
                                                ft.Text(
                                                    format_kurus_tl(exp),
                                                    size=11,
                                                    weight=ft.FontWeight.W_600,
                                                    color=theme.DANGER_FG,
                                                    text_align=ft.TextAlign.CENTER,
                                                ),
                                                ft.Container(
                                                    height=exp_h,
                                                    bgcolor="#66717A",
                                                    border_radius=ft.BorderRadius.all(12),
                                                    padding=ft.Padding.only(bottom=6, left=4, right=4),
                                                    alignment=ft.Alignment.BOTTOM_CENTER,
                                                    content=ft.Text(
                                                        right_label,
                                                        size=11,
                                                        weight=ft.FontWeight.W_700,
                                                        color=theme.PRIMARY,
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
            )

        chart_area = ft.Column(spacing=10, controls=month_groups)
    else:
        total_flow = fallback_income_kurus + fallback_expense_kurus
        inc_ratio = (fallback_income_kurus / total_flow) if total_flow > 0 else 0.0
        chart_area = ft.Container(
            bgcolor=theme.SURFACE_ALT,
            border=ft.Border.all(1, theme.BORDER_SUBTLE),
            border_radius=ft.BorderRadius.all(14),
            padding=ft.Padding.all(12),
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.ProgressBar(
                        value=inc_ratio,
                        bar_height=7,
                        color=theme.ICE_TURQUOISE,
                        bgcolor=theme.CHART_TRACK,
                        border_radius=ft.BorderRadius.all(6),
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        wrap=True,
                        spacing=8,
                        run_spacing=4,
                        controls=[
                            ft.Text(
                                f"{left_label}: {format_kurus_tl(fallback_income_kurus)}",
                                size=11.5,
                                weight=ft.FontWeight.W_600,
                                color=theme.SUCCESS_FG,
                            ),
                            ft.Text(
                                f"{right_label}: {format_kurus_tl(fallback_expense_kurus)}",
                                size=11.5,
                                weight=ft.FontWeight.W_600,
                                color=theme.DANGER_FG if fallback_expense_kurus > 0 else theme.TEXT_MUTED,
                            ),
                        ],
                    ),
                ],
            ),
        )

    return ft.Container(
        bgcolor=theme.SURFACE,
        border=ft.Border.all(1, theme.BORDER),
        border_radius=ft.BorderRadius.all(26),
        padding=ft.Padding.all(18),
        shadow=theme.CARD_SHADOW,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#4A5359", "#353C41"],
        ),
        content=ft.Column(
            spacing=12,
            controls=[
                header_row,
                amount_row,
                chart_area,
            ],
        ),
    )


def bento_kpi_tile(
    *,
    label: str,
    value: str,
    sub_text: str,
    sub_color: str = theme.TEXT_MUTED,
    progress: float | None = None,
    on_click: Callable | None = None,
) -> ft.Container:
    """Referans konseptteki eşit yükseklikli, kompakt 2×2 editoryal buzlu KPI karosu."""
    bottom_controls: list[ft.Control] = [
        ft.Text(
            sub_text,
            size=11,
            weight=ft.FontWeight.W_500,
            color=sub_color,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        ),
    ]
    if progress is not None:
        bottom_controls.append(
            ft.ProgressBar(
                value=max(0.0, min(1.0, float(progress))),
                bar_height=4,
                color=theme.ICE_TURQUOISE,
                bgcolor=theme.CHART_TRACK,
                border_radius=ft.BorderRadius.all(4),
            )
        )

    return ft.Container(
        height=118,
        bgcolor=theme.SURFACE,
        border=ft.Border.all(1, theme.BORDER),
        border_radius=ft.BorderRadius.all(22),
        padding=ft.Padding.all(14),
        shadow=theme.CARD_SHADOW,
        expand=True,
        ink=on_click is not None,
        on_click=on_click,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            spacing=4,
            controls=[
                ft.Text(
                    label,
                    size=12,
                    weight=ft.FontWeight.W_500,
                    color=theme.TEXT_SECONDARY,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Text(
                    value,
                    size=18,
                    weight=ft.FontWeight.W_700,
                    color=theme.PRIMARY,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Column(spacing=5, controls=bottom_controls),
            ],
        ),
    )


def ice_quick_actions_card(
    *,
    title: str,
    subtitle: str,
    actions: list[tuple[str, ft.IconData, Callable, int | None]],
) -> ft.Container:
    """Referans konseptteki ışıklı buz-turkuaz öne çıkan aksiyon kartı.

    Koyu zeminde ferah kontrast oluşturur ve tüm hızlı işlemleri tek zarif blokta toplar.
    """
    chips: list[ft.Control] = []
    for label, icon, handler, badge in actions:
        chip_content: list[ft.Control] = [
            ft.Stack(
                width=42,
                height=42,
                controls=[
                    ft.Container(
                        width=42,
                        height=42,
                        border_radius=ft.BorderRadius.all(14),
                        bgcolor=theme.NAVY_DEEP,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(icon, size=20, color=theme.ICE_TURQUOISE_LIGHT),
                    ),
                    *(
                        [
                            ft.Container(
                                right=0,
                                top=0,
                                padding=ft.Padding.symmetric(horizontal=5, vertical=1),
                                border_radius=ft.BorderRadius.all(10),
                                bgcolor="#D94A4A",
                                content=ft.Text(
                                    str(badge),
                                    size=9.5,
                                    weight=ft.FontWeight.W_700,
                                    color="#FFFFFF",
                                ),
                            )
                        ]
                        if badge and badge > 0
                        else []
                    ),
                ],
            ),
            ft.Text(
                label,
                size=10.5,
                weight=ft.FontWeight.W_700,
                color=theme.TEXT_ON_ICE,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
        ]
        chips.append(
            ft.Container(
                expand=True,
                border_radius=ft.BorderRadius.all(14),
                padding=ft.Padding.symmetric(vertical=4, horizontal=2),
                ink=True,
                on_click=handler,
                content=ft.Column(
                    spacing=5,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=chip_content,
                ),
            )
        )

    return ft.Container(
        border_radius=ft.BorderRadius.all(24),
        padding=ft.Padding.all(16),
        shadow=theme.CARD_SHADOW,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[theme.ICE_TURQUOISE_LIGHT, "#B0D2D9"],
        ),
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(
                            title,
                            size=17,
                            font_family=theme.FONT_DISPLAY,
                            weight=ft.FontWeight.W_700,
                            color=theme.TEXT_ON_ICE,
                        ),
                        ft.Text(
                            subtitle,
                            size=11.5,
                            color="#2B485E",
                        ),
                    ],
                ),
                ft.Row(
                    spacing=6,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=chips,
                ),
            ],
        ),
    )


def activity_announcement_card(
    ann: dict[str, Any],
    *,
    on_click: Callable | None = None,
) -> ft.Container:
    """Referans 3. ekrandan esinlenen buzlu editoryal aktivite / duyuru kartı."""
    author = str(ann.get("created_by_name") or "Site Yönetimi")
    date_txt = format_iso_date_tr(ann.get("created_at")).split(" ")[0]

    return ft.Container(
        bgcolor=theme.SURFACE,
        border=ft.Border.all(1, theme.BORDER),
        border_radius=ft.BorderRadius.all(20),
        padding=ft.Padding.symmetric(horizontal=14, vertical=13),
        shadow=theme.CARD_SHADOW,
        ink=on_click is not None,
        on_click=on_click,
        content=ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(
                    width=36,
                    height=36,
                    border_radius=ft.BorderRadius.all(18),
                    bgcolor=theme.SECONDARY_SOFT,
                    border=ft.Border.all(1, theme.SECONDARY),
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        initials_of(author),
                        size=12,
                        weight=ft.FontWeight.W_700,
                        color=theme.ICE_TURQUOISE,
                    ),
                ),
                ft.Column(
                    spacing=5,
                    expand=True,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    author,
                                    size=11,
                                    color=theme.ICE_TURQUOISE,
                                    weight=ft.FontWeight.W_600,
                                ),
                                ft.Text(
                                    date_txt,
                                    size=10.5,
                                    color=theme.TEXT_MUTED,
                                ),
                            ],
                        ),
                        ft.Text(
                            str(ann.get("title", "")),
                            size=13.5,
                            weight=ft.FontWeight.W_700,
                            color=theme.PRIMARY,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            str(ann.get("content", "")),
                            size=12,
                            color=theme.TEXT_SECONDARY,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            ],
        ),
    )


def loading_view(message: str = "Veriler yükleniyor...") -> ft.Container:
    """Yükleniyor durumu."""
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=48, horizontal=16),
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            controls=[
                ft.ProgressRing(width=30, height=30, stroke_width=3, color=theme.ICE_TURQUOISE),
                ft.Text(message, size=12.5, color=theme.TEXT_MUTED),
            ],
        ),
    )


def empty_view(
    title: str,
    subtitle: str = "Gösterilecek kayıt bulunamadı.",
    *,
    icon: ft.IconData = ft.Icons.INBOX_OUTLINED,
) -> ft.Container:
    """Boş liste durumu — her ekranda tam genişliğe oturur."""
    return info_card(
        ft.Row(
            controls=[
                ft.Column(
                    expand=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    controls=[
                        ft.Container(
                            width=46,
                            height=46,
                            border_radius=ft.BorderRadius.all(14),
                            bgcolor=theme.SURFACE_ALT,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(icon, size=22, color=theme.ICE_TURQUOISE),
                        ),
                        ft.Text(title, size=14, weight=ft.FontWeight.W_700, color=theme.PRIMARY),
                        ft.Text(
                            subtitle,
                            size=12,
                            color=theme.TEXT_MUTED,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                )
            ]
        ),
        padding=22,
    )


def error_view(
    message: str,
    on_retry: Callable[[], None] | None = None,
) -> ft.Container:
    """Bağlantı / yetki / sunucu hatası ve Tekrar Dene kartı."""
    controls: list[ft.Control] = [
        ft.Container(
            width=46,
            height=46,
            border_radius=ft.BorderRadius.all(14),
            bgcolor="#522631",
            alignment=ft.Alignment.CENTER,
            content=ft.Icon(ft.Icons.WIFI_OFF_OUTLINED, size=22, color=theme.DANGER_FG),
        ),
        ft.Text(
            "İşlem tamamlanamadı",
            size=14.5,
            weight=ft.FontWeight.W_700,
            color=theme.DANGER_FG,
        ),
        ft.Text(
            message,
            size=12.5,
            color=theme.PRIMARY,
            text_align=ft.TextAlign.CENTER,
        ),
    ]
    if on_retry is not None:
        controls.append(
            primary_button(
                "Tekrar Dene",
                icon=ft.Icons.REFRESH_ROUNDED,
                on_click=lambda _e: on_retry(),
            )
        )
    return info_card(
        ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
            controls=controls,
        ),
        padding=20,
        bgcolor=theme.DANGER_BG,
        border_color="#6D3240",
        elevated=False,
    )


def primary_button(
    text: str,
    on_click: Callable | None = None,
    *,
    icon: ft.IconData | None = None,
    bgcolor: str = theme.ICE_TURQUOISE,
    color: str | None = None,
    expand: bool = False,
    disabled: bool = False,
    action: ft.ClientAction | None = None,
) -> ft.FilledButton:
    """İmza buz-turkuaz (veya anlamsal renkli) yüksek kontrastlı özel buton."""
    # Açık buz-turkuaz üzerinde koyu lacivert metin; koyu/durum butonlarında beyaz metin
    text_color = color
    if text_color is None:
        if bgcolor in {theme.ICE_TURQUOISE, theme.ICE_TURQUOISE_LIGHT, theme.PRIMARY}:
            text_color = theme.TEXT_ON_ICE
        else:
            text_color = "#FFFFFF"

    return ft.FilledButton(
        content=text,
        icon=icon,
        bgcolor=bgcolor,
        color=text_color,
        height=48,
        expand=expand,
        disabled=disabled,
        on_click=on_click,
        action=action,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=16),
        ),
    )


def secondary_button(
    text: str,
    on_click: Callable | None = None,
    *,
    icon: ft.IconData | None = None,
    expand: bool = False,
    disabled: bool = False,
    action: ft.ClientAction | None = None,
) -> ft.OutlinedButton:
    """Buzlu kenarlıklı zarif ikincil buton."""
    return ft.OutlinedButton(
        content=text,
        icon=icon,
        height=44,
        expand=expand,
        disabled=disabled,
        on_click=on_click,
        action=action,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=15),
            color=theme.ICE_TURQUOISE,
            side=ft.BorderSide(1, theme.BORDER),
        ),
    )
