"""Mobil istemciye özel para (kuruş/TL), tarih ve etiket biçimlendirme yardımcıları.

Not: İstemci paketi sunucu `src/` modüllerini kesinlikle import etmez;
APK paketleme kökü yalnızca `mobile/` dizinidir.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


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
