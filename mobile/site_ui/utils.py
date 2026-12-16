"""Mobil istemciye özel para (kuruş/TL), tarih ve etiket biçimlendirme yardımcıları.

Not: İstemci paketi sunucu `src/` modüllerini kesinlikle import etmez;
APK paketleme kökü yalnızca `mobile/` dizinidir.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlparse


def format_kurus_tl(kurus: int | None) -> str:
    """Tam sayı kuruş değerini Türkçe TL biçiminde döndürür (ör. 150050 -> '1.500,50 TL')."""
    if kurus is None:
        return "0,00 TL"
    negatif = kurus < 0
    mutlak = abs(int(kurus))
    tl_kismi = mutlak // 100
    kurus_kismi = mutlak % 100
    binlik = f"{tl_kismi:,}".replace(",", ".")
    isaret = "-" if negatif else ""
    return f"{isaret}{binlik},{kurus_kismi:02d} TL"


def parse_tl_to_kurus(raw: str) -> int:
    """Kullanıcının girdiği TL metnini (ör. '1.500,50' veya '500') tam sayı kuruşa çevirir.

    Finansal işlemlerde `float` kullanmaz; `Decimal` ile hassas dönüşüm yapar.
    """
    metin = (raw or "").strip().replace("TL", "").replace("₺", "").strip()
    if not metin:
        raise ValueError("Lütfen geçerli bir tutar girin.")

    # Türkçe biçim: '1.500,50' -> '1500.50'
    if "," in metin and "." in metin:
        metin = metin.replace(".", "").replace(",", ".")
    elif "," in metin:
        metin = metin.replace(",", ".")

    try:
        dec = Decimal(metin)
    except InvalidOperation as exc:
        raise ValueError("Tutar geçerli bir sayı olmalıdır (ör. 1500 veya 1500,50).") from exc

    if dec <= 0:
        raise ValueError("Tutar sıfırdan büyük olmalıdır.")

    kurus = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(kurus)


def format_iso_date_tr(iso_val: str | None) -> str:
    """ISO tarih veya UTC zaman damgasını Türkçe okunabilir biçime çevirir."""
    if not iso_val:
        return "—"
    metin = str(iso_val).strip()
    try:
        if len(metin) == 10 and metin[4] == "-" and metin[7] == "-":
            dt = datetime.strptime(metin, "%Y-%m-%d")
            return dt.strftime("%d.%m.%Y")
        temiz = metin.replace("Z", "+00:00")
        dt = datetime.fromisoformat(temiz)
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return metin


def format_period_tr(period: str | None) -> str:
    """YYYY-MM dönemini Türkçe ay-yıl metnine çevirir (ör. '2026-11' -> 'Kasım 2026')."""
    if not period:
        return "—"
    aylar = {
        "01": "Ocak",
        "02": "Şubat",
        "03": "Mart",
        "04": "Nisan",
        "05": "Mayıs",
        "06": "Haziran",
        "07": "Temmuz",
        "08": "Ağustos",
        "09": "Eylül",
        "10": "Ekim",
        "11": "Kasım",
        "12": "Aralık",
    }
    parcalar = str(period).split("-")
    if len(parcalar) == 2 and parcalar[1] in aylar:
        return f"{aylar[parcalar[1]]} {parcalar[0]}"
    return str(period)


ROLE_LABELS: dict[str, str] = {
    "ADMIN": "Site Yöneticisi",
    "RESIDENT": "Site Sakini",
    "AUDITOR": "Denetçi (Salt Okunur)",
}

RELATION_LABELS: dict[str, str] = {
    "OWNER": "Malik",
    "TENANT": "Kiracı",
}

DUE_STATUS_LABELS: dict[str, str] = {
    "PAID": "Ödendi",
    "OVERDUE": "Vadesi Geçmiş",
    "PARTIAL": "Kısmi Ödendi",
    "UNPAID": "Ödenmedi",
}

PAYMENT_REQUEST_STATUS_LABELS: dict[str, str] = {
    "PENDING": "Onay Bekliyor",
    "APPROVED": "Onaylandı",
    "REJECTED": "Reddedildi",
}

TICKET_STATUS_LABELS: dict[str, str] = {
    "OPEN": "Açık",
    "IN_PROGRESS": "İşlemde",
    "RESOLVED": "Çözüldü",
    "CLOSED": "Kapatıldı",
}

DIRECTION_LABELS: dict[str, str] = {
    "INCOME": "Gelir",
    "EXPENSE": "Gider",
}


def label_for(mapping: dict[str, str], key: str | None) -> str:
    if not key:
        return "—"
    return mapping.get(str(key).upper(), str(key))


# ---------------------------------------------------------------------------
# Kalıcı API Sunucu Adresi Depolaması (Yalnızca api_base_url — Sır/Token YOK)
# ---------------------------------------------------------------------------

def validate_and_normalize_api_url(raw: str) -> str:
    """Kullanıcının girdiği API sunucu adresini doğrular ve `/api/v1` biçimine normalize eder.

    Boş, boşluk içeren, geçersiz şemalı veya sunucu adı eksik adresleri reddeder.
    """
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValueError("Sunucu API adresi boş olamaz.")
    if any(ch.isspace() for ch in cleaned):
        raise ValueError("Sunucu API adresi boşluk karakteri içeremez.")

    if "://" not in cleaned:
        cleaned = f"http://{cleaned}"

    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Sunucu adresi http:// veya https:// ile başlamalıdır.")
    if not parsed.hostname:
        raise ValueError("Geçerli bir sunucu adı veya IP adresi giriniz.")
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("Geçersiz port numarası.") from exc

    normalized = cleaned.rstrip("/")
    if not normalized.endswith("/api/v1"):
        normalized = f"{normalized}/api/v1"
    return normalized


def _get_client_settings_path() -> Path:
    """Flet 1.1.4 / Android uygulama veri dizininde tekil ayar dosyası yolunu döndürür."""
    storage_dir = os.getenv("FLET_APP_STORAGE_DATA", "").strip()
    base_dir = Path(storage_dir) if storage_dir else (Path.home() / ".mobil_site_yonetim")
    return base_dir / "client_settings.json"


def load_saved_api_url() -> str | None:
    """Cihazda kalıcı olarak kayıtlı API adresini okur; yoksa veya bozuksa None döner."""
    try:
        settings_path = _get_client_settings_path()
        if not settings_path.exists():
            return None
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        raw_url = data.get("api_base_url")
        if not isinstance(raw_url, str) or not raw_url.strip():
            return None
        return validate_and_normalize_api_url(raw_url)
    except Exception:
        return None


def save_api_url(raw_url: str) -> tuple[bool, str]:
    """Yalnızca doğrulanmış API sunucu adresini cihaza atomik olarak kaydeder.

    JWT token, parola veya kullanıcı bilgisi kesinlikle diske yazılmaz.
    Dönen değer: (kayit_basarili_mi, normalize_edilmis_url).
    """
    normalized = validate_and_normalize_api_url(raw_url)
    try:
        settings_path = _get_client_settings_path()
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = settings_path.with_suffix(".tmp")
        payload = json.dumps({"api_base_url": normalized}, ensure_ascii=False, indent=2)
        tmp_path.write_text(payload, encoding="utf-8")
        os.replace(tmp_path, settings_path)
        return True, normalized
    except Exception:
        return False, normalized
