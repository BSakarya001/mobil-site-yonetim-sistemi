"""Gider tahmin modeli (GiderTahminModeli) ve kronolojik testleri (Geliştirici B)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from src.model import GiderTahminModeli, kronolojik_degerlendir
from src.veri import veri_temizle, veri_yukle

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ORNEK_CSV = PROJECT_ROOT / "data" / "ornek.csv"


def test_fit_ve_predict_son_uc_ay_ortalamasi() -> None:
    """Model yalnızca son `window=3` ayın ortalamasını kullanarak tahmin üretmelidir."""
    seri = [100000, 200000, 300000, 600000, 900000]
    model = GiderTahminModeli(window=3).fit(seri)

    assert model.is_fitted_ is True
    # Son 3 ay: (300000 + 600000 + 900000) / 3 = 600000 kuruş = 6000.00 TL
    assert model.predict() == 600000
    assert model.predict_tl() == Decimal("6000.00")


def test_fit_oncesi_predict_hata_verir() -> None:
    model = GiderTahminModeli(window=3)
    with pytest.raises(RuntimeError, match="fit"):
        model.predict()


def test_yetersiz_veri_reddedilir() -> None:
    model = GiderTahminModeli(window=3)
    with pytest.raises(ValueError, match="en az 3"):
        model.fit([500000, 520000])


def test_negatif_deger_reddedilir() -> None:
    model = GiderTahminModeli(window=3)
    with pytest.raises(ValueError, match="negatif"):
        model.fit([500000, -100, 520000])


def test_eksik_deger_reddedilir() -> None:
    model = GiderTahminModeli(window=3)
    with pytest.raises(ValueError, match="eksik"):
        model.fit([500000, None, 520000])

    with pytest.raises(ValueError, match="eksik"):
        model.fit([500000, float("nan"), 520000])


def test_gecersiz_window_reddedilir() -> None:
    with pytest.raises(ValueError, match="Pencere"):
        GiderTahminModeli(window=0)
    with pytest.raises(ValueError, match="Pencere"):
        GiderTahminModeli(window=-2)


def test_kronolojik_degerlendirme_veri_sizintisi_olmadan_calisir() -> None:
    """data/ornek.csv üzerinde son 6 ay kronolojik olarak değerlendirilebilmelidir."""
    temiz = veri_temizle(veri_yukle(ORNEK_CSV))
    sonuc = kronolojik_degerlendir(
        temiz["total_expense_kurus"],
        test_ay_sayisi=6,
        window=3,
        periods=temiz["period"],
    )

    assert sonuc["test_ay_sayisi"] == 6
    assert len(sonuc["detaylar"]) == 6
    assert sonuc["model_mae_tl"] >= 0
    assert sonuc["naive_mae_tl"] >= 0

    # İlk test ayının tahmini yalnızca eğitim geçmişinin son 3 ayına eşit olmalıdır
    ilk = sonuc["detaylar"][0]
    egitim_son_uc = list(temiz["total_expense_kurus"])[ilk["index"] - 3 : ilk["index"]]
    beklenen = round(sum(egitim_son_uc) / 3)
    assert ilk["model_pred_kurus"] == beklenen
