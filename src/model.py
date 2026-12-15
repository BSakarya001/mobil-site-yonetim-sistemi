"""Basit hareketli ortalama tabanlı aylık site gider tahmin modeli.

Geliştirici B sorumluluğundadır.
Bu model karmaşık makine öğrenmesi iddiası taşımayan, açıklanabilir ve şeffaf bir
istatistiksel baseline'dır: son `window` (varsayılan 3) geçerli ayın gider ortalamasını
kullanarak bir sonraki ayın toplam giderini (kuruş cinsinden) tahmin eder.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import math


class GiderTahminModeli:
    """Son `window` ayın hareketli ortalamasıyla bir sonraki ay giderini tahmin eder."""

    def __init__(self, window: int = 3) -> None:
        if isinstance(window, bool) or not isinstance(window, int) or window < 1:
            raise ValueError("Pencere boyutu (window) en az 1 olan bir tam sayı olmalıdır.")
        self.window: int = window
        self.son_degerler_: list[int] | None = None
        self.is_fitted_: bool = False

    @staticmethod
    def _validate_series(series: Iterable[Any]) -> list[int]:
        """Girdi serisindeki eksik, negatif veya sayısal olmayan değerleri reddeder."""
        if series is None or isinstance(series, (str, bytes)):
            raise ValueError("Girdi geçerli bir sayısal seri olmalıdır.")

        values: list[int] = []
        for idx, item in enumerate(series):
            if item is None:
                raise ValueError(f"Seride eksik (None) değer bulundu (indeks: {idx}).")
            if isinstance(item, bool):
                raise ValueError(f"Seride boolean değer kabul edilmez (indeks: {idx}).")
            if isinstance(item, float):
                if math.isnan(item) or math.isinf(item):
                    raise ValueError(f"Seride eksik/geçersiz (NaN/Inf) değer bulundu (indeks: {idx}).")
                if not item.is_integer():
                    raise ValueError(
                        f"Kuruş değerleri tam sayı olmalıdır (indeks: {idx}, değer: {item})."
                    )
                val = int(item)
            elif isinstance(item, int):
                val = item
            else:
                try:
                    # numpy integer/float türlerini güvenli dönüştür
                    float_val = float(item)
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"Seride sayısal olmayan değer bulundu (indeks: {idx}, değer: {item!r})."
                    ) from exc
                if math.isnan(float_val) or math.isinf(float_val):
                    raise ValueError(f"Seride eksik/geçersiz (NaN/Inf) değer bulundu (indeks: {idx}).")
                if not float_val.is_integer():
                    raise ValueError(
                        f"Kuruş değerleri tam sayı olmalıdır (indeks: {idx}, değer: {item})."
                    )
                val = int(float_val)

            if val < 0:
                raise ValueError(f"Seride negatif gider tutarı bulunamaz (indeks: {idx}, değer: {val}).")
            values.append(val)

        return values

    def fit(self, series: Iterable[Any]) -> GiderTahminModeli:
        """Verilen kronolojik aylık gider serisinden son `window` ayı öğrenir.

        Args:
            series: Kronolojik sıralı aylık toplam gider tutarları (kuruş).

        Returns:
            Eğitilmiş model örneği (`self`).

        Raises:
            ValueError: Veri sayısı `window` değerinden azsa veya eksik/negatif değer varsa.
        """
        temiz_degerler = self._validate_series(series)
        if len(temiz_degerler) < self.window:
            raise ValueError(
                f"Model eğitimi için en az {self.window} geçerli aylık veri gereklidir "
                f"(verilen: {len(temiz_degerler)})."
            )

        self.son_degerler_ = temiz_degerler[-self.window :]
        self.is_fitted_ = True
        return self

    def predict(self) -> int:
        """Bir sonraki ayın beklenen toplam giderini tam sayı kuruş olarak döndürür.

        Raises:
            RuntimeError: `fit()` çağrılmadan `predict()` çağrılırsa.
        """
        if not self.is_fitted_ or self.son_degerler_ is None:
            raise RuntimeError("Tahmin yapmadan önce model `fit()` ile eğitilmelidir.")

        toplam = sum(Decimal(v) for v in self.son_degerler_)
        ortalama = (toplam / Decimal(self.window)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return int(ortalama)

    def predict_tl(self) -> Decimal:
        """Bir sonraki ayın beklenen toplam giderini TL (2 ondalık `Decimal`) olarak döndürür."""
        kurus = self.predict()
        return (Decimal(kurus) / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def kronolojik_degerlendir(
    series: Iterable[Any],
    test_ay_sayisi: int = 6,
    window: int = 3,
    periods: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Veri sızıntısı olmadan kronolojik (ileri yürüyen) değerlendirme yapar.

    İlk aylar eğitim, son `test_ay_sayisi` ay test olarak ayrılır. Her test ayı için
    model yalnızca o aydan önceki gözlemlerle eğitilir; sonuçlar bir önceki ayı aynen
    tahmin eden saf baseline (naive) ile MAE (TL ve kuruş) üzerinden karşılaştırılır.
    """
    if isinstance(test_ay_sayisi, bool) or not isinstance(test_ay_sayisi, int) or test_ay_sayisi < 1:
        raise ValueError("test_ay_sayisi en az 1 olan bir tam sayı olmalıdır.")

    degerler = GiderTahminModeli._validate_series(series)
    if len(degerler) < window + test_ay_sayisi:
        raise ValueError(
            f"Kronolojik değerlendirme için en az {window + test_ay_sayisi} aylık veri gerekir "
            f"(verilen: {len(degerler)})."
        )

    donem_listesi: list[str] | None = list(periods) if periods is not None else None
    if donem_listesi is not None and len(donem_listesi) != len(degerler):
        raise ValueError("`periods` uzunluğu `series` uzunluğuyla eşit olmalıdır.")

    baslangic = len(degerler) - test_ay_sayisi
    detaylar: list[dict[str, Any]] = []
    model_hatalari: list[int] = []
    naive_hatalari: list[int] = []

    for idx in range(baslangic, len(degerler)):
        gecmis = degerler[:idx]  # Yalnızca geçmiş aylar — veri sızıntısı yok
        gercek = degerler[idx]

        model = GiderTahminModeli(window=window).fit(gecmis)
        tahmin_model = model.predict()
        tahmin_naive = gecmis[-1]  # Önceki ayı aynen tahmin eden baseline

        hata_model = abs(gercek - tahmin_model)
        hata_naive = abs(gercek - tahmin_naive)
        model_hatalari.append(hata_model)
        naive_hatalari.append(hata_naive)

        detaylar.append(
            {
                "index": idx,
                "period": donem_listesi[idx] if donem_listesi is not None else f"t+{idx}",
                "actual_kurus": gercek,
                "model_pred_kurus": tahmin_model,
                "naive_pred_kurus": tahmin_naive,
                "model_abs_err_kurus": hata_model,
                "naive_abs_err_kurus": hata_naive,
                "actual_tl": round(gercek / 100.0, 2),
                "model_pred_tl": round(tahmin_model / 100.0, 2),
                "naive_pred_tl": round(tahmin_naive / 100.0, 2),
            }
        )

    model_mae_kurus = sum(model_hatalari) / len(model_hatalari)
    naive_mae_kurus = sum(naive_hatalari) / len(naive_hatalari)

    return {
        "window": window,
        "egitim_baslangic_ay_sayisi": baslangic,
        "test_ay_sayisi": test_ay_sayisi,
        "model_mae_kurus": round(model_mae_kurus, 2),
        "model_mae_tl": round(model_mae_kurus / 100.0, 2),
        "naive_mae_kurus": round(naive_mae_kurus, 2),
        "naive_mae_tl": round(naive_mae_kurus / 100.0, 2),
        "detaylar": detaylar,
    }
