"""ReportLab tabanlı Türkçe QR kodlu PDF tahsilat makbuzu üretimi ve doğrulama HTML sayfası.

Üretilen belge 'Tahsilat Makbuzu — Akademik Demo' başlığını taşır; banka dekontu
veya yasal e-fatura değildir. QR kod yalnızca merkezi doğrulama bağlantısını içerir,
kişisel veri veya ödeme tutarı barındırmaz.
"""

from __future__ import annotations

import html
import os
from dataclasses import dataclass
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from src.utils import (
    build_verify_url,
    format_date_tr,
    generate_file_key,
    get_logger,
    kurus_to_tl_str,
    load_settings,
    safe_private_path,
)

logger = get_logger(__name__)

_FONT_REGULAR = "SiteSans"
_FONT_BOLD = "SiteSans-Bold"
_FONTS_REGISTERED = False


@dataclass(frozen=True)
class ReceiptPdfData:
    """PDF makbuz üretimi için gerekli veriler."""

    receipt_no: str
    verification_token: str
    site_name: str
    paid_at: str
    created_at: str
    block_name: str
    apartment_number: str
    period: str
    payer_name: str
    amount_kurus: int
    description: str


def _find_font_pair() -> tuple[Path, Path] | None:
    """Türkçe karakter destekli TrueType font çiftini (Regular, Bold) bulur."""
    candidates: list[tuple[str, str]] = [
        # Linux (GitHub Actions Ubuntu / Debian)
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ),
        (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ),
        # Windows sistem fontları
        (
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
        ),
        (
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
        ),
        (
            r"C:\Windows\Fonts\calibri.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ),
    ]
    for reg_str, bold_str in candidates:
        reg_path = Path(reg_str)
        bold_path = Path(bold_str)
        if reg_path.exists() and bold_path.exists():
            return reg_path, bold_path
    return None


def ensure_turkish_fonts() -> tuple[str, str]:
    """Türkçe uyumlu TrueType fontları ReportLab'e kaydeder ve font adlarını döndürür."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return _FONT_REGULAR, _FONT_BOLD

    pair = _find_font_pair()
    if pair is not None:
        reg_path, bold_path = pair
        pdfmetrics.registerFont(TTFont(_FONT_REGULAR, str(reg_path)))
        pdfmetrics.registerFont(TTFont(_FONT_BOLD, str(bold_path)))
        _FONTS_REGISTERED = True
        return _FONT_REGULAR, _FONT_BOLD

    logger.warning("Türkçe TrueType font bulunamadı; varsayılan Helvetica kullanılacak.")
    return "Helvetica", "Helvetica-Bold"


def generate_receipt_pdf(
    data: ReceiptPdfData,
    private_files_dir: Path | None = None,
    existing_file_key: str | None = None,
    verify_base_url: str | None = None,
) -> str:
    """Gerçek QR kodlu ve Türkçe karakter destekli PDF makbuz üretir.

    Dönen değer: Özel dosya dizinine göreli `file_key` (örn. `receipts/<hex>.pdf`).
    """
    settings = load_settings()
    base_dir = private_files_dir or settings.private_files_dir
    file_key = existing_file_key or generate_file_key("receipts", ".pdf")
    target_path = safe_private_path(base_dir, file_key)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    verify_url = build_verify_url(data.verification_token, base_url=verify_base_url)
    font_regular, font_bold = ensure_turkish_fonts()

    # Atomik yazım için önce geçici dosyaya üret
    tmp_path = target_path.with_suffix(".tmp.pdf")
    try:
        _draw_receipt_pdf(tmp_path, data, verify_url, font_regular, font_bold)
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return file_key


def _draw_receipt_pdf(
    output_path: Path,
    data: ReceiptPdfData,
    verify_url: str,
    font_regular: str,
    font_bold: str,
) -> None:
    """A4 sayfasına kurumsal makbuz ve gerçek ReportLab QR kodunu çizer."""
    page_w, page_h = A4
    c = canvas.Canvas(str(output_path), pagesize=A4)
    c.setTitle(f"Tahsilat Makbuzu - {data.receipt_no}")
    c.setAuthor(data.site_name)

    navy = colors.HexColor("#18334F")
    teal = colors.HexColor("#117B79")
    light_bg = colors.HexColor("#F4F6F8")
    border_gray = colors.HexColor("#D0D7DE")
    text_dark = colors.HexColor("#1F2328")
    text_muted = colors.HexColor("#57606A")

    margin = 20 * mm

    # Üst kurumsal başlık bandı
    header_h = 34 * mm
    c.setFillColor(navy)
    c.rect(0, page_h - header_h, page_w, header_h, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont(font_bold, 16)
    c.drawString(margin, page_h - 14 * mm, data.site_name)

    c.setFont(font_regular, 11)
    c.drawString(margin, page_h - 22 * mm, "Tahsilat Makbuzu — Akademik Demo")

    c.setFont(font_bold, 10)
    c.drawRightString(page_w - margin, page_h - 14 * mm, f"Makbuz No: {data.receipt_no}")
    c.setFont(font_regular, 9)
    c.drawRightString(
        page_w - margin,
        page_h - 22 * mm,
        f"Düzenleme: {format_date_tr(data.created_at)}",
    )

    # Akademik demo uyarı bandı
    y_cursor = page_h - header_h - 12 * mm
    c.setFillColor(light_bg)
    c.setStrokeColor(teal)
    c.setLineWidth(1)
    c.roundRect(margin, y_cursor - 6 * mm, page_w - 2 * margin, 11 * mm, 3, fill=1, stroke=1)
    c.setFillColor(navy)
    c.setFont(font_regular, 8.5)
    c.drawString(
        margin + 4 * mm,
        y_cursor - 2 * mm,
        "Bilgi: Bu belge akademik demo kapsamında üretilmiş tahsilat makbuzudur; banka dekontu veya e-fatura değildir.",
    )

    # Makbuz bilgi tablosu
    y_cursor -= 18 * mm
    c.setFillColor(navy)
    c.setFont(font_bold, 11)
    c.drawString(margin, y_cursor, "Ödeme ve Daire Bilgileri")
    y_cursor -= 4 * mm

    rows = [
        ("Makbuz Seri No", data.receipt_no),
        ("İşlem Tarihi", format_date_tr(data.paid_at)),
        ("Blok / Daire", f"{data.block_name} — Daire {data.apartment_number}"),
        ("Aidat Dönemi", data.period),
        ("Ödeyen / İlgili", data.payer_name),
        ("Tahsil Edilen Tutar", kurus_to_tl_str(data.amount_kurus)),
        ("Açıklama", data.description[:95]),
    ]

    row_h = 10 * mm
    label_w = 52 * mm
    table_w = page_w - 2 * margin

    for idx, (label, val) in enumerate(rows):
        row_y = y_cursor - (idx + 1) * row_h
        if idx % 2 == 0:
            c.setFillColor(light_bg)
            c.rect(margin, row_y, table_w, row_h, fill=1, stroke=0)
        c.setStrokeColor(border_gray)
        c.setLineWidth(0.5)
        c.rect(margin, row_y, table_w, row_h, fill=0, stroke=1)

        c.setFillColor(text_muted)
        c.setFont(font_bold, 9.5)
        c.drawString(margin + 4 * mm, row_y + 3.2 * mm, label)

        c.setFillColor(navy if label == "Tahsil Edilen Tutar" else text_dark)
        c.setFont(font_bold if label == "Tahsil Edilen Tutar" else font_regular, 10)
        c.drawString(margin + label_w, row_y + 3.2 * mm, val)

    # QR Doğrulama Kutusu
    qr_box_top = y_cursor - len(rows) * row_h - 14 * mm
    qr_box_h = 62 * mm
    qr_box_y = qr_box_top - qr_box_h

    c.setFillColor(colors.white)
    c.setStrokeColor(teal)
    c.setLineWidth(1.2)
    c.roundRect(margin, qr_box_y, table_w, qr_box_h, 4, fill=1, stroke=1)

    # Gerçek ReportLab QR kodu çizimi (kişisel veri YOK — yalnız doğrulama URL'si)
    qr_size = 44 * mm
    qr_widget = qr.QrCodeWidget(verify_url, barLevel="M")
    bounds = qr_widget.getBounds()
    w = bounds[2] - bounds[0]
    h = bounds[3] - bounds[1]
    drawing = Drawing(qr_size, qr_size, transform=[qr_size / w, 0, 0, qr_size / h, 0, 0])
    drawing.add(qr_widget)
    renderPDF.draw(drawing, c, margin + 6 * mm, qr_box_y + 9 * mm)

    # QR sağ taraf bilgilendirme metni
    info_x = margin + qr_size + 14 * mm
    c.setFillColor(navy)
    c.setFont(font_bold, 11)
    c.drawString(info_x, qr_box_top - 11 * mm, "Merkezi Belge Doğrulama (QR)")

    c.setFillColor(text_dark)
    c.setFont(font_regular, 9)
    c.drawString(
        info_x,
        qr_box_top - 19 * mm,
        "Telefonunuzun kamerasıyla QR kodu okutarak bu makbuzun",
    )
    c.drawString(
        info_x,
        qr_box_top - 24 * mm,
        "merkezi sunucuda kayıtlı ve geçerli olduğunu doğrulayabilirsiniz.",
    )

    c.setFillColor(text_muted)
    c.setFont(font_bold, 8.5)
    c.drawString(info_x, qr_box_top - 34 * mm, f"Seri No: {data.receipt_no}")
    c.setFont(font_regular, 8)
    c.drawString(info_x, qr_box_top - 41 * mm, "Alternatif Doğrulama Kodu:")
    c.setFillColor(navy)
    c.setFont(font_bold, 8)
    c.drawString(info_x, qr_box_top - 47 * mm, data.verification_token)

    c.setFillColor(text_muted)
    c.setFont(font_regular, 7.5)
    c.drawString(
        info_x,
        qr_box_top - 55 * mm,
        "Not: QR kod kişisel bilgi, tutar veya banka ödeme bilgisi içermez.",
    )

    # Alt bilgi
    c.setStrokeColor(border_gray)
    c.setLineWidth(0.5)
    c.line(margin, 18 * mm, page_w - margin, 18 * mm)
    c.setFillColor(text_muted)
    c.setFont(font_regular, 8)
    c.drawString(
        margin,
        12 * mm,
        "Mobil Site Yönetim Sistemi — Merkezi FastAPI + SQLite Sunucusu tarafından üretilmiştir.",
    )

    c.showPage()
    c.save()


def render_verification_html(is_valid: bool, receipt_no: str | None = None) -> str:
    """Tarayıcıda açılacak Türkçe QR makbuz doğrulama sayfasını üretir.

    Üçüncü taraf script/izleme içermez; kişisel veri veya tutar göstermez.
    """
    if is_valid and receipt_no:
        safe_no = html.escape(receipt_no)
        badge_bg = "#117B79"
        badge_text = "GEÇERLİ BELGE"
        title_text = "Makbuz Doğrulandı"
        body_html = (
            f"<p class='desc'>Bu tahsilat makbuzu merkezi sistemde kayıtlı ve geçerlidir.</p>"
            f"<div class='meta'><span class='label'>Makbuz Seri No:</span>"
            f"<span class='value'>{safe_no}</span></div>"
            f"<p class='note'>Gizlilik gereği bu sayfada kişisel bilgiler, daire bilgisi ve ödeme tutarı gösterilmez.</p>"
        )
    else:
        badge_bg = "#B42318"
        badge_text = "GEÇERSİZ BELGE"
        title_text = "Belge Doğrulanamadı"
        body_html = (
            "<p class='desc'>Bu doğrulama koduna ait geçerli bir tahsilat makbuzu bulunamadı "
            "veya belge iptal edilmiştir.</p>"
            "<p class='note'>Kodu doğru girdiğinizden emin olun. Sorun devam ederse site yönetimiyle iletişime geçin.</p>"
        )

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="referrer" content="no-referrer">
  <title>{title_text} — Mobil Site Yönetim Sistemi</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      background-color: #F4F6F8;
      color: #1F2328;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
    }}
    .card {{
      background: #FFFFFF;
      border-radius: 12px;
      box-shadow: 0 4px 16px rgba(24, 51, 79, 0.10);
      max-width: 440px;
      width: 100%;
      overflow: hidden;
    }}
    .header {{
      background: #18334F;
      color: #FFFFFF;
      padding: 20px 24px;
    }}
    .header h1 {{ font-size: 18px; margin-bottom: 4px; }}
    .header p {{ font-size: 13px; opacity: 0.85; }}
    .content {{ padding: 24px; }}
    .badge {{
      display: inline-block;
      background: {badge_bg};
      color: #FFFFFF;
      font-weight: 700;
      font-size: 13px;
      letter-spacing: 0.5px;
      padding: 6px 14px;
      border-radius: 999px;
      margin-bottom: 16px;
    }}
    .desc {{ font-size: 15px; line-height: 1.5; margin-bottom: 16px; }}
    .meta {{
      background: #F4F6F8;
      border: 1px solid #D0D7DE;
      border-radius: 8px;
      padding: 12px 14px;
      margin-bottom: 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .label {{ font-size: 13px; color: #57606A; font-weight: 600; }}
    .value {{ font-size: 15px; color: #18334F; font-weight: 700; font-family: monospace; }}
    .note {{ font-size: 12px; color: #57606A; line-height: 1.45; }}
  </style>
</head>
<body>
  <main class="card">
    <header class="header">
      <h1>Mobil Site Yönetim Sistemi</h1>
      <p>Tahsilat Makbuzu — Akademik Demo Doğrulama</p>
    </header>
    <section class="content">
      <span class="badge">{badge_text}</span>
      {body_html}
    </section>
  </main>
</body>
</html>
"""
