"""Veri yükleme, doğrulama ve temizleme testleri (Geliştirici B)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.veri import GEREKLI_SUTUNLAR, veri_dogrula, veri_ozeti, veri_temizle, veri_yukle

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ORNEK_CSV = PROJECT_ROOT / "data" / "ornek.csv"


def _ornek_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "period": "2025-03",
                "assessed_kurus": 8000000,
                "collected_kurus": 7100000,
                "personnel_kurus": 2500000,
                "energy_kurus": 950000,
                "cleaning_kurus": 650000,
                "maintenance_kurus": 450000,
                "other_kurus": 210000,
            },
            {
                "period": "2025-01",
                "assessed_kurus": 8000000,
                "collected_kurus": 6500000,
                "personnel_kurus": 2500000,
                "energy_kurus": 1200000,
                "cleaning_kurus": 650000,
                "maintenance_kurus": 500000,
                "other_kurus": 200000,
            },
            {
                "period": "2025-02",
                "assessed_kurus": 8000000,
                "collected_kurus": 6900000,
                "personnel_kurus": 2500000,
                "energy_kurus": 1100000,
                "cleaning_kurus": 650000,
                "maintenance_kurus": 700000,
                "other_kurus": 180000,
            },
        ]
    )


def test_gercek_ornek_csv_yukleme_ve_temizleme() -> None:
    """Repodaki data/ornek.csv dosyası en az 18 ardışık ay içermeli ve temizlenmelidir."""
    ham = veri_yukle(ORNEK_CSV)
    temiz = veri_temizle(ham)

    assert len(temiz) >= 18
    assert list(temiz["period"]) == sorted(temiz["period"])
    assert (temiz["total_expense_kurus"] > 0).all()
    assert temiz["period"].is_unique

    ozet = veri_ozeti(temiz)
    assert ozet["ay_sayisi"] == len(temiz)
    assert ozet["genel_tahsilat_orani_pct"] is not None
    assert 0 < ozet["genel_tahsilat_orani_pct"] <= 100


def test_kronolojik_siralama_ve_turetilen_sutunlar() -> None:
    """Karışık sıradaki dönemler kronolojik sıralanmalı ve toplam gider doğru hesaplanmalıdır."""
    ham = _ornek_dataframe()
    temiz = veri_temizle(ham)

    assert list(temiz["period"]) == ["2025-01", "2025-02", "2025-03"]
    # 2025-01 giderleri: 2500000 + 1200000 + 650000 + 500000 + 200000 = 5050000
    assert int(temiz.loc[0, "total_expense_kurus"]) == 5050000
    # Net kasa: 6500000 - 5050000 = 1450000
    assert int(temiz.loc[0, "net_cash_kurus"]) == 1450000
    assert float(temiz.loc[0, "collection_rate_pct"]) == pytest.approx(81.25, rel=1e-4)


def test_eksik_kolon_reddedilir() -> None:
    ham = _ornek_dataframe().drop(columns=["energy_kurus"])
    rapor = veri_dogrula(ham)
    assert rapor["gecerli"] is False
    assert any("energy_kurus" in h for h in rapor["hatalar"])

    with pytest.raises(ValueError, match="energy_kurus"):
        veri_temizle(ham)


def test_tekrar_eden_donem_reddedilir() -> None:
    ham = _ornek_dataframe()
    ham.loc[2, "period"] = "2025-01"
    with pytest.raises(ValueError, match="Tekrar eden dönem"):
        veri_temizle(ham)


def test_gecersiz_donem_bicimi_reddedilir() -> None:
    ham = _ornek_dataframe()
    ham.loc[0, "period"] = "2025-13"
    with pytest.raises(ValueError, match="Geçersiz 'period' biçimi"):
        veri_temizle(ham)


def test_eksik_deger_sessizce_silinmez_hata_verir() -> None:
    ham = _ornek_dataframe()
    ham.loc[1, "cleaning_kurus"] = None
    with pytest.raises(ValueError, match="eksik değer"):
        veri_temizle(ham)


def test_negatif_tutar_reddedilir() -> None:
    ham = _ornek_dataframe()
    ham.loc[0, "maintenance_kurus"] = -100
    with pytest.raises(ValueError, match="negatif tutar"):
        veri_temizle(ham)


def test_csv_dosyasi_yoksa_hata_verir(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        veri_yukle(tmp_path / "olmayan.csv")


def test_bos_csv_dosyasi_hata_verir(tmp_path: Path) -> None:
    bos = tmp_path / "bos.csv"
    bos.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="boş"):
        veri_yukle(bos)


def test_sifir_tahakkuk_paydasinda_hata_vermez_nan_doner() -> None:
    ham = _ornek_dataframe()
    ham.loc[1, "assessed_kurus"] = 0
    ham.loc[1, "collected_kurus"] = 0
    temiz = veri_temizle(ham)
    assert pd.isna(temiz.loc[0, "collection_rate_pct"])
    assert set(GEREKLI_SUTUNLAR).issubset(temiz.columns)
