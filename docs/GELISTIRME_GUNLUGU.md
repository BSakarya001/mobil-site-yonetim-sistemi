# Geliştirme Günlüğü

Bu günlük yalnızca gerçek geliştirme tarihlerinde gerçekleştirilen ve doğrulanan çalışmaları kaydeder. Yapay geçmiş oluşturulmamıştır.

---

## 2026-12-12 — Geliştirici A (Büşra — `BSakarya001`)

- **Dal:** `feat/devA-backend`
- **Amaç:** Ana teknik şartnamede (`docs/ANA_TEKNIK_SARTNAME.md`) Geliştirici A'ya atanan tüm merkezi backend, veritabanı, güvenlik, finans, PDF makbuz, QR kod doğrulama, test, CI ve dokümantasyon görevlerini tamamlamak.
- **Yapılan İşler:**
  1. Çalışma ortamı kontrol edildi; eksik olan Python 3.12 (`3.12.10`) kullanıcı onayıyla kuruldu, proje içi `.venv` sanal ortamı oluşturuldu ve gerçek paket sürümleri `requirements.txt` dosyasına sabitlendi.
  2. `.gitignore` güncellendi, `.env.example`, `docs/ANA_TEKNIK_SARTNAME.md` ve `data/ornek_daireler.csv` eklendi.
  3. `src/utils.py` içinde merkezi yapılandırma, `float` kullanmayan `Decimal`/kuruş para yardımcıları, tarih doğrulama, JPEG/PNG magic-byte kontrolü, yol geçişi koruması (`safe_private_path`) ve güvenli loglama yazıldı.
  4. `src/db.py` içinde 12 tabloluk SQLite şeması (`PRAGMA foreign_keys=ON`, `WAL`, `user_version=1`), `BEGIN IMMEDIATE` atomik transaction yöneticisi, tekrar çalıştırılabilir demo seed ve SQLite Online Backup API tabanlı yedekleme/geri yükleme aracı geliştirildi.
  5. `src/security.py` içinde Argon2 parola özetleme, sabit HS256 algoritmalı JWT üretimi/doğrulaması, rol/daire yetkilendirme bağımlılıkları ve kayan pencere hız sınırlayıcı geliştirildi.
  6. `src/schemas.py` içinde `extra="forbid"` ve `StrictInt` kurallı Pydantic v2 API modelleri tanımlandı.
  7. `src/fatura.py` içinde Türkçe TrueType font destekli kurumsal **Tahsilat Makbuzu — Akademik Demo** PDF üreticisi, gerçek ReportLab QR kod bileşeni ve üçüncü taraf izleme içermeyen Türkçe tarayıcı doğrulama HTML sayfası oluşturuldu.
  8. `src/services.py` ve `src/api.py` içinde tüm site yönetimi, aidat tahakkuku, kısmi/tam ödeme, atomik onay/red, manuel idempotent tahsilat, gelir-gider, finansal raporlama, PDF makbuz ve QR doğrulama uç noktaları tamamlandı. Geliştirici B'nin `src/api_iletisim.py` router'ı için otomatik bağlantı noktası hazırlandı.
  9. `tests/` altında 24 kapsamlı otomatik test fonksiyonu yazıldı ve çalıştırıldı (**24 passed, 0 failed, 0 skipped, 0 error**).
  10. İzole geçici dizinde `python -m src.db --init-demo` (çift çalıştırma idempotency), `--backup`, `--restore` ve canlı `uvicorn` sunucusu üzerinde `/api/v1/health` (`200`), `/docs` (`200`), `/openapi.json` (`200`, 25 yol) doğrulandı ve test sunucusu güvenli biçimde kapatıldı.
  11. `.github/workflows/tests.yml` CI iş akışı, `docs/API_SOZLESMESI.md`, `docs/VERITABANI.md`, `docs/GELISTIRICI_B_ENTEGRASYON_REHBERI.md`, `docs/TEST_RAPORU.md` ve A'dan Z'ye `README.md` hazırlandı.
- **Karşılaşılan Sorunlar ve Çözümleri:**
  - *Sorun:* Bilgisayarda yalnızca Windows Store Python yer tutucusu vardı, kurulu Python yoktu.  
    *Çözüm:* Kullanıcı onayıyla resmî Python 3.12.10 `--scope user` ile kuruldu ve tüm bağımlılıklar yalnızca `.venv` içine yüklendi.
  - *Sorun:* ReportLab'in varsayılan Helvetica fontu Türkçe karakterleri (`ç, ğ, ı, İ, ö, ş, ü`) desteklemiyor.  
    *Çözüm:* `src/fatura.py` içinde Windows (`arial.ttf`) ve Linux/CI (`DejaVuSans.ttf` / `LiberationSans`) için otomatik TrueType font keşfi ve kaydı eklendi.
  - *Sorun:* Starlette 1.10 / FastAPI `TestClient` `httpx` ile 1 adet deprecation uyarısı verdi.  
    *Çözüm:* Tüm 24 test başarıyla geçti; uyarı belgelenerek takip altına alındı.
- **Sonraki Adımlar (Geliştirici B — Solin):**
  - Flet mobil arayüzü (`main.py`, `mobile/`), arıza/duyuru API'si (`src/api_iletisim.py`), veri analizi ve tahmin modeli (`data/ornek.csv`, `src/veri.py`, `src/model.py`, `notebooks/kesif.ipynb`, `tests/test_veri.py`, `tests/test_model.py`), fiziksel Android telefon QR tarama testi ve APK derlemesi.
