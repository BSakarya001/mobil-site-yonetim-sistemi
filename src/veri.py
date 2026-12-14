"""Aylık site finansal CSV verilerini yükleme, doğrulama ve temizleme modülü.

Geliştirici B sorumluluğundadır.
Hatalı satırlar sessizce silinmez; doğrulama ihlallerinde ayrıntılı Türkçe
`ValueError` fırlatılır veya `veri_dogrula` ile yapılandırılmış rapor döndürülür.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

PERIOD_REGEX = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

GIDER_SUTUNLARI: tuple[str, ...] = (
    "personnel_kurus",
    "energy_kurus",
    "cleaning_kurus",
    "maintenance_kurus",
    "other_kurus",
)

SAYISAL_SUTUNLAR: tuple[str, ...] = (
    "assessed_kurus",
    "collected_kurus",
    *GIDER_SUTUNLARI,
)

GEREKLI_SUTUNLAR: tuple[str, ...] = (
    "period",
    *SAYISAL_SUTUNLAR,
)


def veri_yukle(path: str | Path) -> pd.DataFrame:
    """Belirtilen CSV dosyasını ham DataFrame olarak yükler.

    Args:
        path: CSV dosyasının yolu.

    Returns:
        Yüklenen ham `pandas.DataFrame`.

    Raises:
        FileNotFoundError: Dosya bulunamazsa.
        ValueError: Dosya boşsa veya okunamıyorsa.
    """
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Veri dosyası bulunamadı: {csv_path}")
    if not csv_path.is_file():
        raise ValueError(f"Belirtilen yol bir dosya değil: {csv_path}")

    try:
        df = pd.read_csv(csv_path, dtype={"period": str})
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"CSV dosyası boş: {csv_path}") from exc

    if df.empty:
        raise ValueError(f"CSV dosyasında hiç veri satırı yok: {csv_path}")

    return df


def veri_dogrula(df: pd.DataFrame) -> dict[str, Any]:
    """DataFrame üzerinde şema, dönem, eksik değer, tekrar ve negatiflik denetimi yapar.

    Hatalı satırları silmeden tüm sorunları raporlar.

    Returns:
        `{"gecerli": bool, "hatalar": list[str], "satir_sayisi": int}` sözlüğü.
    """
    hatalar: list[str] = []

    if not isinstance(df, pd.DataFrame):
        return {
            "gecerli": False,
            "hatalar": ["Girdi geçerli bir pandas DataFrame nesnesi olmalıdır."],
            "satir_sayisi": 0,
        }

    # 1. Gerekli sütun kontrolü
    eksik_sutunlar = [s for s in GEREKLI_SUTUNLAR if s not in df.columns]
    if eksik_sutunlar:
        hatalar.append(
            f"Eksik zorunlu sütunlar: {', '.join(eksik_sutunlar)}"
        )
        return {
            "gecerli": False,
            "hatalar": hatalar,
            "satir_sayisi": len(df),
        }

    if len(df) == 0:
        hatalar.append("Veri kümesi boş; en az bir aylık kayıt gereklidir.")
        return {"gecerli": False, "hatalar": hatalar, "satir_sayisi": 0}

    # 2. Eksik (NaN / boş) değer kontrolü
    for sutun in GEREKLI_SUTUNLAR:
        na_mask = df[sutun].isna()
        if sutun == "period":
            bos_str = df[sutun].fillna("").astype(str).str.strip().eq("")
            na_mask = na_mask | bos_str
        if na_mask.any():
            satirlar = [int(i) for i in df.index[na_mask].tolist()]
            hatalar.append(
                f"'{sutun}' sütununda eksik değer bulundu (satırlar: {satirlar})."
            )

    # 3. Geçerli YYYY-MM dönem biçimi ve tekrar eden dönem kontrolü
    temiz_donemler = df["period"].dropna().astype(str).str.strip()
    gecersiz_donem_satirlari = [
        int(idx)
        for idx, val in temiz_donemler.items()
        if not PERIOD_REGEX.match(val)
    ]
    if gecersiz_donem_satirlari:
        hatalar.append(
            "Geçersiz 'period' biçimi (beklenen YYYY-MM) bulunan satırlar: "
            f"{gecersiz_donem_satirlari}"
        )

    tekrar_mask = temiz_donemler.duplicated(keep=False)
    if tekrar_mask.any():
        tekrarlananlar = sorted(temiz_donemler[tekrar_mask].unique().tolist())
        hatalar.append(
            f"Tekrar eden dönem kayıtları bulundu: {', '.join(tekrarlananlar)}"
        )

    # 4. Sayısal sütunlarda tür, tam sayı (kuruş) ve negatif tutar kontrolü
    for sutun in SAYISAL_SUTUNLAR:
        seri = df[sutun]
        dolu_seri = seri.dropna()
        sayisal = pd.to_numeric(dolu_seri, errors="coerce")

        gecersiz_sayi = sayisal.isna()
        if gecersiz_sayi.any():
            satirlar = [int(i) for i in dolu_seri.index[gecersiz_sayi].tolist()]
            hatalar.append(
                f"'{sutun}' sütununda sayısal olmayan değer bulundu (satırlar: {satirlar})."
            )
            continue

        # Kuruş alanları tam sayı olmalıdır
        ondalikli = (sayisal % 1) != 0
        if ondalikli.any():
            satirlar = [int(i) for i in sayisal.index[ondalikli].tolist()]
            hatalar.append(
                f"'{sutun}' sütununda tam sayı olmayan (kuruş dışı) değer bulundu (satırlar: {satirlar})."
            )

        negatif = sayisal < 0
        if negatif.any():
            satirlar = [int(i) for i in sayisal.index[negatif].tolist()]
            hatalar.append(
                f"'{sutun}' sütununda negatif tutar bulundu (satırlar: {satirlar})."
            )

    return {
        "gecerli": len(hatalar) == 0,
        "hatalar": hatalar,
        "satir_sayisi": len(df),
    }


def veri_temizle(df: pd.DataFrame) -> pd.DataFrame:
    """Ham aylık finans DataFrame'ini doğrular, türleri sabitler, sıralar ve türetilmiş sütunları ekler.

    Hatalı satırlar sessizce silinmez; doğrulama başarısızsa ayrıntılı `ValueError` fırlatılır.

    Türetilen sütunlar:
    - `total_expense_kurus`: Beş gider kategorisinin toplamı (int64)
    - `net_cash_kurus`: `collected_kurus - total_expense_kurus` (int64)
    - `collection_rate_pct`: `collected_kurus / assessed_kurus * 100` (payda 0 ise NaN)
    """
    rapor = veri_dogrula(df)
    if not rapor["gecerli"]:
        detay = " | ".join(rapor["hatalar"])
        raise ValueError(f"Veri doğrulama başarısız: {detay}")

    temiz = df.loc[:, list(GEREKLI_SUTUNLAR)].copy()
    temiz["period"] = temiz["period"].astype(str).str.strip()

    for sutun in SAYISAL_SUTUNLAR:
        temiz[sutun] = pd.to_numeric(temiz[sutun], errors="raise").astype("int64")

    # Kronolojik sıralama (YYYY-MM leksikografik olarak kronolojiktir)
    temiz = temiz.sort_values("period", ascending=True).reset_index(drop=True)

    # Türetilmiş finansal metrikler
    temiz["total_expense_kurus"] = temiz.loc[:, list(GIDER_SUTUNLARI)].sum(axis=1).astype("int64")
    temiz["net_cash_kurus"] = (temiz["collected_kurus"] - temiz["total_expense_kurus"]).astype("int64")

    # Sıfır paydada güvenli bölme (NaN)
    temiz["collection_rate_pct"] = (
        temiz["collected_kurus"]
        .div(temiz["assessed_kurus"].where(temiz["assessed_kurus"] > 0))
        .mul(100.0)
        .round(2)
    )

    return temiz


def veri_ozeti(df: pd.DataFrame) -> dict[str, Any]:
    """Temizlenmiş aylık finans verisi için temel özet istatistiklerini döndürür."""
    if "total_expense_kurus" not in df.columns:
        df = veri_temizle(df)

    toplam_tahakkuk = int(df["assessed_kurus"].sum())
    toplam_tahsilat = int(df["collected_kurus"].sum())
    toplam_gider = int(df["total_expense_kurus"].sum())
    ortalama_gider = int(round(df["total_expense_kurus"].mean()))
    genel_tahsilat_orani = (
        round((toplam_tahsilat / toplam_tahakkuk) * 100.0, 2)
        if toplam_tahakkuk > 0
        else None
    )

    return {
        "ay_sayisi": int(len(df)),
        "ilk_donem": str(df["period"].iloc[0]),
        "son_donem": str(df["period"].iloc[-1]),
        "toplam_tahakkuk_kurus": toplam_tahakkuk,
        "toplam_tahsilat_kurus": toplam_tahsilat,
        "toplam_gider_kurus": toplam_gider,
        "ortalama_aylik_gider_kurus": ortalama_gider,
        "genel_tahsilat_orani_pct": genel_tahsilat_orani,
    }
