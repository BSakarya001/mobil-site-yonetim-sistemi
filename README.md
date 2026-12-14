# Mobil Site Yönetim Sistemi (`mobil-site-yonetim-sistemi`)

Python, Flet, FastAPI ve SQLite tabanlı; aidat tahakkuku, ödeme bildirimi ve onayı, gelir-gider yönetimi, **QR kodlu PDF tahsilat makbuzu + merkezi belge doğrulaması**, arıza/duyuru iletişimi ve aylık finansal veri analizi özelliklerine sahip mobil istemci-sunucu sistemi.

> **Dal ve Sürüm Durumu (2026-12-15 — `feat/devB-mobile`):** Bu dal Geliştirici B (**Solin**) sorumluluğundaki Python/Flet Android mobil uygulamasını, arıza/duyuru iletişim API'sini (`src/api_iletisim.py`), yapay aylık finansal veri kümesini (`data/ornek.csv`), veri temizleme/tahmin modelini (`src/veri.py`, `src/model.py`), keşifsel veri analizi defterini (`notebooks/kesif.ipynb`) ve ilgili otomatik testleri içerir. Geliştirici A (**Büşra — `BSakarya001`**) sorumluluğundaki merkezi FastAPI backend, SQLite şeması, güvenlik, finans ve QR PDF üretimi `feat/devA-backend` dalında tamamlanmıştır; iki dal `dev` üzerinde birleştirilecektir.

---

## 1. Proje Özeti, Problem Tanımı ve Amaç

Konut sitelerinde aidat, kısmi ödeme, banka dekontu kontrolü, kasa takibi ve makbuz doğrulama süreçlerinin dağınık tablolarda yürütülmesi çift kayıt, hatalı borç bakiyesi ve yetkisiz erişim risklerine yol açar.

Bu sistem tek bir merkezi FastAPI + SQLite sunucusu ve Python/Flet mobil istemcisi üzerinden:
- **Site Yöneticisinin** blok, daire, sakin (malik/kiracı), toplu aidat, ödeme onay/reddi, manuel tahsilat, gelir-gider, talep ve duyuruları yönetmesini,
- **Site Sakininin** yalnızca kendi aktif dairesine ait borçları görmesini, havale/EFT bildirimi ve isteğe bağlı JPEG/PNG dekont göndermesini, onaylanan ödemeler için QR kodlu PDF makbuz indirmesini ve arıza talebi açmasını,
- **Denetçinin** tüm finansal kayıtları değiştirme yetkisi olmadan salt okunur biçimde inceleyebilmesini,
- Üretilen her makbuzun gerçek QR kod veya doğrulama kodu üzerinden merkezi sunucuda doğrulanabilmesini sağlar.

---

## 2. Kapsam ve Gerçek Durum Tablosu

| Özellik / Modül | Sorumlu | Durum | Gerçek Kanıt |
|---|---|---|---|
| Merkezi FastAPI backend, SQLite (12 tablo), Argon2/JWT, finans ve QR PDF | Geliştirici A (Büşra) | Tamamlandı (`feat/devA-backend`) | `24 passed` (izole birleşik testte `45/45`) |
| Flet 1.1.4 mobil istemci, 10 rol bazlı ekran, özel yüzen dock ve 2026 koyu tema | Geliştirici B (Solin) | **Tamamlandı** | `main.py`, `mobile/site_ui/**`, 360/390/430 px tarayıcı QA |
| Arıza/talep ve duyuru API (`src/api_iletisim.py`) + testleri | Geliştirici B (Solin) | **Tamamlandı** | `tests/test_iletisim.py` + canlı E2E `QA-13` |
| QR kodla uygulama içi doğrulama ekranı (`makbuz_dogrulama.py`) | Geliştirici B (Solin) | **Tamamlandı** | `VALID`/`INVALID`/`NETWORK_ERROR` canlı API testi (`QA-11`, `QA-12`) |
| Yapay aylık CSV, veri temizleme, `GiderTahminModeli(w=3)` ve EDA Notebook | Geliştirici B (Solin) | **Tamamlandı** | `data/ornek.csv` (24 ay), `tests/test_veri.py`, `tests/test_model.py`, `notebooks/kesif.ipynb` (MAE: `2.233,33 TL`) |
| Nihai Android APK derlemesi ve `aapt2` doğrulaması (son tasarım + özgün ikon) | Geliştirici B (Solin) | **Tamamlandı** | `MobilSiteYonetim-v1.0.0.apk` (`139,69 MB`, `v1.0.0`, API `36`, `arm64-v8a`/`armeabi-v7a`/`x86_64`, `2026-12-15 02:04:07`) |
| Fiziksel Android telefon kurulumu, gerçek kamera QR taraması ve ekran görüntüleri | Geliştirici B (Solin) + Geliştirici A (Büşra) | **Bekliyor (Büşra ile yapılacak)** | Bkz. [docs/TEST_RAPORU.md](docs/TEST_RAPORU.md#7-fiziksel-android-telefonda-yapılması-gereken-manuel-kabul-listesi-bölüm-131) |

> **Kapsam Dışı:** Gerçek banka/sanal POS para transferi, yasal e-fatura düzenleme, otomatik gecikme faizi ve uygulama içi özel kamera QR tarayıcısı (yerleşik telefon kamerası kullanılır) MVP dışındadır.

---

## 3. Mimari ve Kullanılan Teknolojiler

```mermaid
flowchart TD
    Y[Yönetici Android / Web] --> UI[Flet 1.1.4 Python İstemcisi]
    S[Sakin Android / Web] --> UI
    D[Denetçi Android / Web] --> UI
    UI -->|HTTPX JSON / Multipart API| API[FastAPI Merkezi Sunucu]
    API --> AUTH[JWT & Rol/Daire Yetki Kontrolü]
    AUTH --> SRV[Finans + İletişim Router]
    SRV --> DB[(Merkezi SQLite)]
    CSV[data/ornek.csv] --> VERI[src/veri.py]
    VERI --> MODEL[src/model.py]
    VERI --> NB[notebooks/kesif.ipynb]
    MODEL --> NB
```

- **İstemci-Sunucu Yalıtımı:** Mobil istemci (`mobile/`) doğrudan SQLite çalıştırmaz ve `src/`, `pandas`, `matplotlib`, `fastapi`, `reportlab` bağımlılıklarını içermez; tüm veri işlemleri HTTPX ile `/api/v1` üzerinden yürütülür.

### Geliştirici B Doğrulanan Gerçek Paket Sürümleri (Python `3.12.10`)

| Paket | Sürüm | Kullanım Alanı |
|---|---|---|
| Python | `3.12.10` | Geliştirici A ile eşleştirilmiş ortak sürüm |
| `flet` | `1.1.4` | Android mobil arayüz (`mobile/requirements.txt`) |
| `httpx` | `0.29.0` | Mobil API istemcisi (`mobile/requirements.txt`) |
| `flet-cli` / `flet-desktop` / `flet-web` | `1.1.4` | Yalnız geliştirme ortamı (APK derleme, masaüstü/web önizleme) |
| `pandas` | `3.1.2` | CSV yükleme, doğrulama, temizleme ve EDA |
| `matplotlib` | `3.11.2` | EDA ve kronolojik model grafikleri |
| `ipykernel` / `nbclient` / `nbformat` | `7.4.0` / `0.11.0` / `5.11.1` | `notebooks/kesif.ipynb` yürütme |
| `pytest` | `9.2.0` | Veri, model ve iletişim otomatik testleri |

---

## 4. Hocanın Proje İskeletine Uyum ve Geliştirici B Dosya Haritası

| Dosya / Klasör | Açıklama | Sorumlu |
|---|---|---|
| `main.py` | Depo kökünden Flet istemcisini (`mobile.site_ui.app.run`) başlatır | Geliştirici B |
| `mobile/main.py`, `mobile/pyproject.toml`, `mobile/requirements.txt` | Bağımsız Android APK giriş noktası ve hafif mobil bağımlılıklar | Geliştirici B |
| `mobile/assets/` | Özgün mimari giriş görseli (`login_hero.jpg`), logo (`app_logo.jpg`, `icon.png`) | Geliştirici B |
| `mobile/site_ui/` | Tema (`theme.py`), bileşenler (`components.py`), yüzen dock (`navigation.py`), HTTPX istemcisi (`api_client.py`), TL/tarih yardımcıları (`utils.py`), uygulama (`app.py`) ve 10 ekran (`screens/`) | Geliştirici B |
| `src/api_iletisim.py` | Arıza/talep (`tickets`) ve duyuru (`announcements`) FastAPI router'ı | Geliştirici B |
| `data/ornek.csv` | 24 ardışık aylık yapay finansal veri kümesi (kuruş tam sayı) | Geliştirici B |
| `src/veri.py` | `veri_yukle`, `veri_dogrula`, `veri_temizle`, `veri_ozeti` | Geliştirici B |
| `src/model.py` | `GiderTahminModeli(window=3)` (`fit`/`predict`/`predict_tl`) ve `kronolojik_degerlendir` | Geliştirici B |
| `tests/test_veri.py`, `tests/test_model.py`, `tests/test_iletisim.py` | 21 otomatik veri, model ve iletişim testi | Geliştirici B |
| `notebooks/kesif.ipynb` | EDA, 4 grafik ve veri sızıntısız kronolojik değerlendirme | Geliştirici B |
| `docs/TEST_RAPORU.md`, `docs/GELISTIRME_GUNLUGU.md` | Gerçek test kanıtları ve günlük geliştirme kayıtları | Ortak (B bölümleri eklendi) |

*(Backend dosyaları `src/db.py`, `src/security.py`, `src/fatura.py`, `src/schemas.py`, `src/services.py`, `src/api.py`, `src/utils.py`, `docs/VERITABANI.md`, `docs/API_SOZLESMESI.md` Geliştirici A'nın `feat/devA-backend` dalındadır.)*

---

## 5. Kurulum ve Çalıştırma (Windows PowerShell)

```powershell
# 1. Depoyu klonlayın ve dalınızı seçin
git clone https://github.com/BSakarya001/mobil-site-yonetim-sistemi.git
cd mobil-site-yonetim-sistemi
git switch feat/devB-mobile

# 2. Python 3.12 sanal ortamı oluşturun
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r mobile/requirements.txt
.\.venv\Scripts\python.exe -m pip install flet-cli==1.1.4 flet-desktop==1.1.4 flet-web==1.1.4 pandas==3.1.2 matplotlib==3.11.2 ipykernel==7.4.0 nbclient==0.11.0 nbformat==5.11.1 pytest==9.2.0 fastapi==0.168.0
```

### İki Terminalle Çalıştırma (Birleşik `dev` Dalında)
- **Terminal 1 (Merkezi Backend — Geliştirici A):**
  ```powershell
  .\.venv\Scripts\python.exe -m src.db --init-demo
  .\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000
  ```
- **Terminal 2 (Mobil İstemci — Geliştirici B):**
  ```powershell
  # Masaüstü pencere:
  .\.venv\Scripts\python.exe main.py

  # Veya tarayıcı telefon çerçevesi önizlemesi:
  .\.venv\Scripts\flet.exe run --web --host 127.0.0.1 --port 8550 main.py
  ```

### Android Bağlantısı ve APK Derleme Notları
- Fiziksel Android testinde backend `--host 0.0.0.0 --port 8000` ile başlatılır ve telefondaki giriş ekranında **Sunucu API Adresi** olarak bilgisayarın yerel Wi-Fi IP adresi (`http://192.168.x.x:8000/api/v1`) girilir (`localhost` telefonda telefonun kendisidir; yerel HTTP yalnız izole ağda yapay demo verileriyle kullanılır).
- **Türkçe Karakter Yolu Notu:** Gradle, proje üst klasöründe Türkçe karakter (`ö`, `ğ`, `ş` vb.) bulunması hâlinde derleme hatası verebilir. Bu nedenle APK derlemesi yalnızca `mobile/` içeriği saf ASCII bir dizine kopyalanarak alınır:
  ```powershell
  # Örnek temiz ASCII derleme dizininde:
  flet build apk --log-format plain --yes
  ```
- Üretilen `.apk` dosyaları `.gitignore` ile Git dışında tutulur ve GitHub Release eki olarak paylaşılır.

### Doğrulanan Nihai Android APK Derleme Sonucu (`aapt2`)

| Alan | Gerçek Değer |
|---|---|
| **Dosya Adı** | `MobilSiteYonetim-v1.0.0.apk` *(derleme çıktısı: `mobil-site-yonetim-sistemi.apk`, Git dışında)* |
| **Boyut** | `139,69 MB` (`146.480.022 bayt`) |
| **Sürüm** | `1.0.0` (`versionCode: 1`) |
| **Paket Kimliği** | `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi` |
| **Derleme Tarihi** | `2026-12-15 02:04:07` |
| **SHA-256** | `2F9D1FA34AFA7D804C5970D33618CED4B7132A261F8D12D40659FD4ABAC66037` |
| **`aapt2` Doğrulaması** | `application-label='Site Yönetim'`, `compileSdkVersion='36'`, `targetSdkVersion='36'` (Android 16), `native-code: 'arm64-v8a' 'armeabi-v7a' 'x86_64'`, özgün `icon.png` uygulama ikonuyla derlendi (`exit code: 0`) |

---

## 6. Mobil Ekranlar ve Tasarım Dili (Geliştirici B)

- **Görsel Kimlik:** Mat kömür-siyah zemin (`#1B1F22`), dumanlı gri cam kartlar (`#3B4248`), derin siyah yüzen alt navigasyon çubuğu (`#131618` + saf beyaz aktif sekme) ve buz-turkuaz (`#BDDCE0`) imza grafik/vurgu kartları.
- **10 Ekran:** `Giriş` (mimari görsel + özgün logo + sunucu modalı), `Özet` (Net Kasa hero kartı + gerçek API verili grafik + eşit yükseklikli 2×2 bento KPI + buz-turkuaz Hızlı İşlemler + Duyurular), `Daireler`, `Aidatlar`, `Ödemeler` (dekont yükleme, onay/red, manuel tahsilat, QR PDF aç/paylaş), `QR Doğrulama` (`VALID`/`INVALID`/`NETWORK_ERROR`), `Finans`, `Talepler`, `Duyurular`, `Profil`.
- **Rol Bazlı Navigasyon:** Yönetici (`Özet`, `Finans`, `Ödemeler`, `Daireler`, `Menü`), Site Sakini (`Ana Sayfa`, `Aidat`, `Talepler`, `Profil`), Denetçi (`Özet`, `Finans`, `Makbuzlar`, `Profil` — tamamen salt okunur).

---

## 7. Veri Analizi ve Gider Tahmin Modeli (`data/ornek.csv`, `src/veri.py`, `src/model.py`, `notebooks/kesif.ipynb`)

- **Veri Kaynağı:** `data/ornek.csv` akademik analiz için oluşturulmuş **24 ardışık aylık (`2025-01` .. `2026-12`) yapay** site finansal toplamlarıdır (tüm tutarlar tam sayı kuruş; toplam gider 5 gider kategorisinden türetilir). Gerçek site istatistiği değildir ve canlı SQLite demo veritabanından bağımsızdır.
- **Veri Temizleme (`src/veri.py`):** Eksik kolon, geçersiz `YYYY-MM`, tekrar dönem, eksik değer ve negatif tutarları sessizce silmeden ayrıntılı Türkçe `ValueError` ile raporlar; veriyi kronolojik sıralar.
- **Tahmin Modeli (`src/model.py`):** `GiderTahminModeli(window=3)` son 3 geçerli ayın hareketli ortalamasını `Decimal` hassasiyetiyle hesaplayan açıklanabilir istatistiksel bir baseline'dır.
- **Gerçek Kronolojik Değerlendirme Sonuçları (ilk 18 ay eğitim, son 6 ay veri sızıntısız test):**
  - `GiderTahminModeli (window=3)` Test MAE: **`2.233,33 TL`**
  - Naive Baseline (önceki ay) Test MAE: **`1.391,67 TL`**
  - Bir sonraki dönem (`2027-01`) tahmini: **`63.766,67 TL`** (`6.376.667 kuruş`)
  - *Sınırlılık:* Kış aylarına geçişte enerji giderlerindeki ani mevsimsel artış nedeniyle 3 aylık ortalama bir miktar gecikme (lag) göstermektedir.

---

## 8. Testler, Geliştirme Günlüğü ve Bilinen Eksikler

- **Test Komutu:** `.\.venv\Scripts\python.exe -m pytest -q tests/test_veri.py tests/test_model.py tests/test_iletisim.py` → **21 passed** (izole A+B birleşik test paketi: **45 passed**, canlı API E2E: **14/14 passed**).
- Ayrıntılı test matrisi: [docs/TEST_RAPORU.md](docs/TEST_RAPORU.md)
- Günlük geliştirme kayıtları: [docs/GELISTIRME_GUNLUGU.md](docs/GELISTIRME_GUNLUGU.md)
- **Henüz Tamamlanmayanlar (Açık Beyan):**
  1. Fiziksel Android telefona derlenen `MobilSiteYonetim-v1.0.0.apk` dosyasının kurulumu ve gerçek telefon kamerasıyla QR tarama kabul testi (`AND-01..AND-09` — Büşra ile birlikte gerçekleştirilecek).
  2. Gerçek cihaz ekran görüntülerinin `docs/ekranlar/` klasörüne eklenmesi.
  3. `feat/devA-backend` ve `feat/devB-mobile` dallarının `dev` üzerinde birleştirilerek ortak `requirements.txt` ve `README.md` backend bölümlerinin bir araya getirilmesi.
