# Mobil Site Yönetim Sistemi (`mobil-site-yonetim-sistemi`)

Python, Flet, FastAPI ve SQLite tabanlı; aidat tahakkuku, ödeme bildirimi ve onayı, gelir-gider yönetimi, **QR kodlu PDF tahsilat makbuzu + merkezi belge doğrulaması**, arıza/duyuru iletişimi ve aylık finansal veri analizi özelliklerine sahip mobil istemci-sunucu sistemi.

> **Proje Durumu (2026-12-16 — Teslime Hazır):** Geliştirici A (**Büşra — `BSakarya001`**) backend/güvenlik/PDF-QR sistemi ile Geliştirici B (**Solin — `solinss`**) Flet 1.1.4 mobil uygulaması, `src/api_iletisim.py` ve veri analizi/model çalışmaları `integration/merge-a-b` dalında birleştirilmiştir. **60/60 otomatik test** (yerel + GitHub Actions CI `#49785456490`) ve **Redmi 10A (Android 11)** üzerinde nihai APK (`MobilSiteYonetim-v1.0.0-final-37b03c0.apk`) dahil fiziksel cihaz doğrulamaları başarıyla tamamlanmıştır.

---

## 1. Proje Adı, Özeti, Problem Tanımı ve Amacı

Konut sitelerinde aidat takibi, kısmi ödemeler, banka dekontlarının kontrolü, kasa bakiyesi hesaplama ve makbuz doğrulama süreçlerinin dağınık tablolarda yürütülmesi çift kayıt, hatalı borç bakiyesi, yetkisiz erişim ve şeffaflık eksikliğine yol açar.

**Projenin Amacı:**
- **Site Yöneticisinin (`ADMIN`):** Blok, daire, sakin (malik/kiracı), toplu aidat, ödeme onay/reddi, manuel tahsilat, gelir-gider, arıza talebi ve duyuruları merkezi sunucu üzerinden hatasız yönetmesini sağlamak,
- **Site Sakininin (`RESIDENT`):** Yalnızca kendi aktif dairesine ait borçları görmesini, havale/EFT bildirimi ve isteğe bağlı JPEG/PNG dekont yüklemesini, onaylanan ödemeler için QR kodlu PDF tahsilat makbuzu indirmesini ve arıza/şikâyet talebi açmasını sağlamak,
- **Denetçinin (`AUDITOR`):** Tüm finansal kayıtları değiştirme yetkisi olmadan salt okunur biçimde inceleyebilmesini sağlamak,
- **Merkezi QR Belge Doğrulaması (P0):** Üretilen her PDF tahsilat makbuzunun telefon kamerasıyla okutulan gerçek QR kod veya alternatif doğrulama kodu üzerinden merkezi sunucuda doğrulanabilmesini sağlamak,
- **Veri Analizi ve Gider Tahmini:** Yapay 24 aylık site finansal verisi üzerinde veri temizleme, keşifsel veri analizi (EDA) ve açıklanabilir hareketli ortalama gider tahmin modeli (`GiderTahminModeli`) sunmaktır.

---

## 2. Kapsam ve Gerçek Durum Tablosu

| Modül / Özellik | Sorumlu | Durum |
|---|---|---|
| Merkezi FastAPI backend, Swagger/OpenAPI ve sağlık kontrolü | Geliştirici A | **Tamamlandı** |
| 12 tabloluk SQLite veritabanı, şema sürümü, idempotent seed, online yedek/geri yükleme | Geliştirici A | **Tamamlandı** |
| Argon2 parola özetleme, HS256 JWT, 3 rol ve daire bazlı yetkilendirme | Geliştirici A | **Tamamlandı** |
| Blok, daire, sakin (malik/kiracı) ve geçmiş ilişki yönetimi | Geliştirici A | **Tamamlandı** |
| Toplu aidat tahakkuku, borç durumu (`PAID`/`OVERDUE`/`PARTIAL`/`UNPAID`) | Geliştirici A | **Tamamlandı** |
| Ödeme bildirimi, güvenli dekont yükleme, atomik onay/red, manuel tahsilat | Geliştirici A | **Tamamlandı** |
| Gelir-gider defteri, kasa bakiyesi, tahsilat oranı, aylık karşılaştırma | Geliştirici A | **Tamamlandı** |
| ReportLab Türkçe QR kodlu PDF makbuz ve merkezi doğrulama (JSON + HTML) | Geliştirici A | **Tamamlandı** |
| Arıza/talep ve duyuru API (`src/api_iletisim.py`) + otomatik router bağlantısı | Geliştirici B | **Tamamlandı** |
| Yöneticiye özel blok bazlı aidat analizi ve ayrıntılı borç takibi (`src/api_analiz.py` + `odemeler.py`) | Geliştirici B | **Tamamlandı** (`feat/admin-analytics`) |
| Flet 1.1.4 mobil istemci (`main.py`, `mobile/`), 10 rol bazlı ekran, 2026 koyu tema | Geliştirici B | **Tamamlandı** |
| Yapay aylık CSV, veri temizleme, `GiderTahminModeli(w=3)` ve EDA Notebook | Geliştirici B | **Tamamlandı** |
| Birleşik otomatik testler (`pytest` — 67/67: 60 mevcut + 7 yönetici analiz testi) ve GitHub Actions CI | Geliştirici A + B | **Tamamlandı** |
| Android APK derlemeleri (`MobilSiteYonetim-v1.0.0-final-37b03c0.apk` + yeni `MobilSiteYonetim-v1.0.0-admin-analytics.apk`) | Geliştirici B + A | **Tamamlandı** |
| Fiziksel Android telefon testleri (`Redmi 10A, Android 11` — temel sürüm `37b03c0` tam doğrulandı; yeni `admin-analytics` APK temel kabul testleri Büşra ile doğrulandı, QR/PDF paylaşım ve yan akışlar yeni APK'da tekrar edilmedi) | Geliştirici A + B | **Kabul Testi Tamamlandı (Kısmi Tekrar / PR #4 Birleştirme Bekliyor)** |

> **Kapsam Dışı:** Gerçek banka/sanal POS entegrasyonu, gerçek para transferi, yasal e-fatura düzenleme, otomatik hukuki gecikme faizi ve uygulama içi özel kamera QR tarayıcısı (yerleşik telefon kamerası kullanılır) MVP kapsamı dışındadır.

---

## 3. Kullanılan Teknolojiler, Sürümler ve Seçim Gerekçeleri

- **Python `3.12.10`:** İki geliştirici makinesinde ve GitHub Actions CI'da eşitlenen sürüm.
- **FastAPI `0.168.0` + Uvicorn `0.56.0` + Pydantic `2.14.4`:** Merkezi HTTP API, `StrictInt` + `extra="forbid"` girdi doğrulama, Swagger/OpenAPI.
- **SQLite 3 (standart `sqlite3`):** Ek veritabanı sunucusu veya Docker gerektirmeden `PRAGMA foreign_keys=ON`, `WAL`, `BEGIN IMMEDIATE` atomik kilitleme ve `Connection.backup()` online yedekleme.
- **PyJWT `2.15.1` + `pwdlib[argon2]==0.4.2` (`argon2-cffi==25.1.0`):** Argon2 parola özetleme ve sabit HS256 algoritmalı JWT.
- **ReportLab `5.1.3`:** Türkçe TrueType fontlu A4 tahsilat makbuzu PDF üretimi ve yerleşik vektörel `QrCodeWidget`.
- **Flet `1.1.4` + HTTPX `0.29.0`:** Python ile Android/masaüstü mobil istemci ve merkezi API iletişimi (`mobile/requirements.txt` içinde izole).
- **Pandas + Matplotlib + Jupyter/ipykernel:** Veri temizleme (`src/veri.py`), gider tahmin modeli (`src/model.py`) ve keşifsel veri analizi (`notebooks/kesif.ipynb`); Android APK paketine dahil edilmez.
- **Pytest `9.2.0` + GitHub Actions:** Birleşik otomatik testler ve sürekli entegrasyon.

---

## 4. Sistem Mimarisi (Mermaid)

```mermaid
flowchart TD
    Y[Yönetici — Flet Android] --> UI[Flet Python İstemcisi]
    S[Site Sakini — Flet Android] --> UI
    D[Denetçi — Flet Android] --> UI
    UI -->|HTTPX JSON / Multipart; dağıtımda HTTPS| API[FastAPI Merkezi Sunucu /api/v1]
    CAM[Telefon Kamerası / Tarayıcı] -->|GET /verify/receipts/token| API
    API --> AUTH[Argon2 / HS256 JWT / Rol ve Daire Yetkisi]
    AUTH --> SRV[İş Kuralları + api_iletisim.py]
    SRV --> DB[(Tek Merkezi SQLite — WAL)]
    SRV --> PDF[ReportLab Türkçe QR PDF]
    SRV --> FILES[Özel Dekont ve PDF Deposu]
    CSV[data/ornek.csv] --> DATA[src/veri.py]
    DATA --> MODEL[src/model.py]
    DATA --> NB[notebooks/kesif.ipynb]
    MODEL --> NB
```

Mobil cihazlar doğrudan SQLite'a bağlanmaz; tüm okuma/yazma işlemleri merkezi FastAPI sunucusu üzerinden yürütülür.

---

## 5. Proje Klasör Yapısı ve Hocanın İskeletine Uyum

Hocamızın istediği 11 zorunlu Python proje iskeleti öğesi (`README.md`, `requirements.txt`, `.gitignore`, `main.py`, `data/ornek.csv`, `src/__init__.py`, `src/veri.py`, `src/model.py`, `src/utils.py`, `tests/test_veri.py`, `notebooks/kesif.ipynb`) eksiksiz korunmuştur:

```text
mobil-site-yonetim-sistemi/
├── README.md                              # [A+B] A'dan Z'ye birleşik dokümantasyon
├── requirements.txt                       # [O] Birleşik backend + analiz + test + mobil referansı
├── .gitignore                             # [O] .venv, .env, *.db*, runtime/, *.apk, *.keystore hariç
├── .env.example                           # [A] Güvenli yer tutuculu ortam değişkenleri
├── main.py                                # [B] Depo kökünden Flet istemcisini başlatır
├── data/
│   ├── ornek.csv                          # [B] 24 aylık yapay finansal veri seti (EDA/model)
│   ├── ornek_daireler.csv                 # [A] Örnek daire listesi
│   └── ciktilar/.gitkeep                  # [B] Yerel analiz çıktıları (Git dışında)
├── src/
│   ├── __init__.py                        # [A] Paket tanımı
│   ├── utils.py                           # [A] Yapılandırma, kuruş/Decimal, tarih, dosya güvenliği
│   ├── db.py                              # [A] 12 tabloluk SQLite şema, seed, online backup/restore
│   ├── security.py                        # [A] Argon2, HS256 JWT, rol/daire yetkisi, hız sınırı
│   ├── schemas.py                         # [A] Pydantic v2 istek/yanıt modelleri
│   ├── fatura.py                          # [A] Türkçe QR kodlu PDF ve doğrulama HTML sayfası
│   ├── services.py                        # [A] Site, aidat, ödeme, finans ve doğrulama kuralları
│   ├── api.py                             # [A] FastAPI uygulaması + api_iletisim router bağlantısı
│   ├── api_iletisim.py                    # [B] Arıza/talep ve duyuru router'ı
│   ├── veri.py                            # [B] CSV yükleme, doğrulama ve temizleme
│   └── model.py                           # [B] GiderTahminModeli(window=3) + kronolojik değerlendirme
├── mobile/
│   ├── main.py                            # [B] Bağımsız Android APK giriş noktası
│   ├── pyproject.toml                     # [B] Flet APK derleme ayarları (yalnız INTERNET izni)
│   ├── requirements.txt                   # [B] Yalnız mobil bağımlılıklar (flet, httpx)
│   ├── assets/                            # [B] login_hero.jpg, app_logo.jpg, icon.png
│   └── site_ui/                           # [B] app.py, api_client.py, navigation.py, theme.py, 10 ekran
├── tests/
│   ├── conftest.py                        # [A] Geçici SQLite ve dosya dizini fixture'ları
│   ├── test_auth.py                       # [A] Kimlik, JWT, rol/daire yetkisi, SQLi (9 test)
│   ├── test_finans.py                     # [A] Site, aidat, ödeme, eş zamanlı onay, rollback, yedek (7 test)
│   ├── test_makbuz_qr.py                  # [A] PDF, Türkçe font, QR doğrulama, gizlilik, regenerate (4 test)
│   ├── test_api.py                        # [A] Sağlık, Swagger, dosya güvenliği, yol geçişi (4 test)
│   ├── test_veri.py                       # [B] CSV yükleme ve temizleme testleri (10 test)
│   ├── test_model.py                      # [B] Gider tahmin modeli testleri (7 test)
│   ├── test_iletisim.py                   # [B] Arıza/talep ve duyuru yetki/durum testleri (4 test)
│   └── test_e2e_client.py                 # [A+B] Kalıcı SiteApiClient ↔ FastAPI entegrasyon testleri
├── notebooks/
│   └── kesif.ipynb                        # [B] Keşifsel veri analizi (EDA), grafikler ve MAE değerlendirmesi
├── docs/
│   ├── ANA_TEKNIK_SARTNAME.md             # [O] Ana teknik şartname (v1.1)
│   ├── API_SOZLESMESI.md                  # [O] Tüm API uç noktaları, şemalar ve hata kodları
│   ├── VERITABANI.md                      # [A] Tablo sözlüğü, ER diyagramı, yedekleme
│   ├── GELISTIRICI_B_ENTEGRASYON_REHBERI.md # [A] Mobil ve iletişim entegrasyon rehberi
│   ├── GELISTIRME_GUNLUGU.md              # [O] Gerçek tarihli ortak geliştirme günlüğü
│   ├── TEST_RAPORU.md                     # [O] Birleşik test, CI, APK ve Android kabul raporu
│   └── ekranlar/.gitkeep                  # [B] Fiziksel cihaz ekran görüntüleri
└── .github/workflows/tests.yml            # [A+B] Python 3.12 + Türkçe font + tam Pytest CI
```

---

## 6. Kurulum ve Çalıştırma (Windows PowerShell)

### 6.1. Depo, Sanal Ortam ve Bağımlılıklar

```powershell
git clone https://github.com/BSakarya001/mobil-site-yonetim-sistemi.git
cd mobil-site-yonetim-sistemi
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

> Rastgele güçlü `JWT_SECRET` üretmek için:
> `.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"`  
> Gerçek `.env` dosyası GitHub'a yüklenmez.

### 6.2. Veritabanı, Demo Veriler ve İki Terminalle Çalıştırma

**Terminal 1 — Merkezi FastAPI Backend:**
```powershell
.\.venv\Scripts\python.exe -m src.db --init-demo
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```
- **Swagger / OpenAPI:** `http://127.0.0.1:8000/docs`
- **Sağlık Kontrolü:** `http://127.0.0.1:8000/api/v1/health`

**Terminal 2 — Flet İstemcisi (Masaüstü Geliştirme):**
```powershell
.\.venv\Scripts\python.exe main.py
```

### 6.3. Fiziksel Android Cihazın Backend Bağlantısı

1. Bilgisayarın yerel Wi-Fi IPv4 adresini `ipconfig` ile öğrenin (ör. `192.168.1.50`).
2. `.env` dosyasında `VERIFY_BASE_URL=http://192.168.1.50:8000` ayarlayın (`localhost` telefonda telefonun kendisini gösterir!).
3. Backend'i tüm yerel ağ arayüzlerinde başlatın (yalnız güvenilen Wi-Fi ve yapay demo verileriyle):
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn src.api:app --host 0.0.0.0 --port 8000
   ```
4. Telefondaki Flet uygulamasının giriş ekranında **Sunucu API Adresi** olarak `http://192.168.1.50:8000/api/v1` girin.

> **Üretim Ortamı Güvenlik Notu:** Dış ağda veya gerçek kullanımda ters vekil (Nginx/Caddy) arkasında **HTTPS (TLS)** zorunludur; açık HTTP yalnızca izole geliştirme ağında yapay demo verileriyle kullanılır.

---

## 7. Kullanıcı Rolleri, Yetkilendirme ve Güvenlik

| Rol | Kod | Yetki Özeti |
|---|---|---|
| Yönetici | `ADMIN` | Blok, daire, sakin, toplu aidat, ödeme onay/red, manuel tahsilat, gelir-gider, talep güncelleme, duyuru yayınlama, PDF yeniden üretim |
| Site Sakini | `RESIDENT` | Yalnız kendi aktif dairelerinin borçları, ödeme bildirimi + dekont, makbuz PDF'i, kendi arıza talepleri, duyuru okuma |
| Denetçi | `AUDITOR` | Salt okunur borç, tahsilat, gelir-gider, finansal özet, makbuz ve duyuru inceleme (tüm yazma işlemleri ve talepler `403`) |

**Temel Güvenlik Önlemleri:**
- Argon2 parola özetleme, sabit HS256 JWT (`alg: none` reddi), her istekte SQLite üzerinden güncel rol/aktiflik/daire kontrolü.
- Rol yükseltme engeli (`extra="forbid"`, sakin kaydında rol sunucuda sabit `RESIDENT`).
- Başka daireye ait borç, dekont, makbuz ve taleplerde bilgi sızıntısını önlemek için `404` yanıtı.
- Dekont yüklemesinde akışlı 5 MB boyut sınırı (`413`), JPEG/PNG magic-byte doğrulaması (`415`), rastgele dosya anahtarı ve `safe_private_path()` yol geçişi koruması.
- Parametreli SQL (SQL Injection koruması), giriş ve açık QR doğrulama hız sınırı (`429`), sır/token içermeyen `audit_logs`.
- Mobil istemcide JWT yalnız uygulama belleğinde tutulur; `mobile/pyproject.toml` yalnızca `android.permission.INTERNET` iznini ister.

---

## 8. Veritabanı Şeması ve ER Diyagramı

12 ilişkisel tablo (`PRAGMA foreign_keys = ON`, `WAL`, `PRAGMA user_version = 1`): `users`, `blocks`, `apartments`, `apartment_residents`, `dues`, `payment_requests`, `payments`, `financial_transactions`, `receipts`, `tickets`, `announcements`, `audit_logs`. Ayrıntılı tablo sözlüğü: [`docs/VERITABANI.md`](docs/VERITABANI.md).

```mermaid
erDiagram
    BLOCKS ||--o{ APARTMENTS : contains
    APARTMENTS ||--o{ APARTMENT_RESIDENTS : has
    USERS ||--o{ APARTMENT_RESIDENTS : belongs
    APARTMENTS ||--o{ DUES : charged
    DUES ||--o{ PAYMENT_REQUESTS : requested
    USERS ||--o{ PAYMENT_REQUESTS : submits
    DUES ||--o{ PAYMENTS : paid
    PAYMENT_REQUESTS o|--o| PAYMENTS : approved_as
    PAYMENTS ||--|| RECEIPTS : recorded
    PAYMENTS o|--|| FINANCIAL_TRANSACTIONS : income
    APARTMENTS ||--o{ TICKETS : reports
    USERS ||--o{ TICKETS : creates
    USERS ||--o{ ANNOUNCEMENTS : publishes
    USERS ||--o{ AUDIT_LOGS : performs
```

**WAL Uyumlu Yedekleme ve Geri Yükleme:**
```powershell
.\.venv\Scripts\python.exe -m src.db --backup runtime\backups\site_yedek.db
.\.venv\Scripts\python.exe -m src.db --restore runtime\backups\site_yedek.db
```

---

## 9. İş Kuralları: Aidat, Ödeme, Finans, İletişim, PDF Makbuz ve QR Doğrulama

- **Finansal Kesinlik:** Para hesaplamalarında **`float` kesinlikle kullanılmaz**; tüm tutarlar kuruş tam sayı (`int`) ve `Decimal` ile işlenir (`1.500,50 TL = 150050 kuruş`). Sıfır/negatif tutarlar ve fazla ödemeler reddedilir.
- **Aidat ve Borç Durumu:** Toplu aidat yalnız aktif dairelere açılır, aynı döneme çift tahakkuk engellenir. Kalan borç `0` ise `PAID`, vade geçmişse `OVERDUE`, kısmi ödenmişse `PARTIAL`, aksi hâlde `UNPAID`.
- **Ödeme Onayı, Reddi ve Manuel Tahsilat:** Onay bekleyen (`PENDING`) bildirimler borcu düşürmez. Yönetici onayı `BEGIN IMMEDIATE` atomik transaction içinde ödeme + gelir hareketi + makbuz + audit log yazar; eş zamanlı çift onay `409` ile engellenir. Ret gerekçesi zorunludur ve bakiyeyi değiştirmez. Manuel tahsilat `idempotency_key` ile mükerrer kaydı engeller.
- **Gelir-Gider ve Raporlar:** Aidat tahakkuku tek başına kasa geliri değildir; net kasa = onaylı gelirler − giderler. Dönem tahsilat oranı sıfır paydada `N/A` döner.
- **Arıza/Talep ve Duyurular (`src/api_iletisim.py`):** Sakin kendi aktif dairesi için talep açar ve yalnızca kendi taleplerini görür; yönetici talep durumunu (`OPEN`/`IN_PROGRESS`/`RESOLVED`/`CLOSED`) ve `admin_note` alanını günceller. Duyuruları yalnız yönetici yayınlar, üç rol de okur.
- **Türkçe PDF Makbuz ve Merkezi QR Doğrulama (`src/fatura.py`):** ReportLab + Türkçe TrueType font ile **Tahsilat Makbuzu — Akademik Demo** üretilir (banka dekontu veya e-fatura değildir). Her makbuzda `secrets.token_urlsafe(32)` ile üretilen benzersiz doğrulama kodu ve `{VERIFY_BASE_URL}/verify/receipts/{token}` içeren gerçek QR kod yer alır. QR içinde kişisel bilgi, daire, tutar veya JWT bulunmaz. `GET /api/v1/receipts/verify/{token}` (JSON) ve `GET /verify/receipts/{token}` (Türkçe HTML) geçerli kayıtta yalnızca `VALID` + `receipt_no`, geçersiz/iptalde genel `404` döndürür (`Cache-Control: no-store`, `Referrer-Policy: no-referrer`). PDF üretimi başarısız olursa ödeme tekrarlanmaz; `POST /api/v1/receipts/{id}/regenerate` aynı seri no ve QR kodu ile yeniden üretir.

Tüm 30+ API uç noktası için bkz. [`docs/API_SOZLESMESI.md`](docs/API_SOZLESMESI.md).

---

## 10. Flet Mobil Uygulama Ekranları ve Tasarım Dili (Geliştirici B)

- **Tasarım:** Mat kömür-siyah zemin (`#1B1F22`), dumanlı gri cam kartlar (`#3B4248`), derin siyah yüzen alt navigasyon (`#131618`) ve buz-turkuaz (`#BDDCE0`) imza vurguları.
- **10 Ekran:** `Giriş`, `Özet`, `Daireler`, `Aidatlar`, `Ödemeler` (dekont seçimi, onay/red, manuel giriş, QR PDF aç/paylaş; yalnızca `ADMIN` rolü için ek **Blok Analizi & Borç** sekmesi), `QR Doğrulama` (`VALID`/`INVALID`/`NETWORK_ERROR`), `Finans`, `Talepler`, `Duyurular`, `Profil`.
- **Yönetici Blok Analizi & Borç Takibi (`src/api_analiz.py` + `GET /api/v1/admin/analytics/dues`):** Yalnızca `ADMIN` rolüne açık (sunucu tarafında `require_roles("ADMIN")` zorunlu: tokensız `401`, `RESIDENT`/`AUDITOR` `403`, `ADMIN` `200`). Blok bazlı tahakkuk/tahsilat/kalan borç grafikleri, tam/kısmi/hiç ödemeyen/vadesi geçmiş daire dağılımı, grafiğe dokunarak blok filtreleme (diğer blok grafikleri korunur), sakin adı/daire no Türkçe araması (`max_length=120`, 121 karakterde `422`), bağımsız kısmi ödeme + vadesi geçmiş gösterimi, çoklu sakin/ödemede çift sayım koruması ve `limit`/`offset` sayfalama sunar. Mevcut `İşlemler & Makbuz` sekmesi varsayılan açık kalır, veritabanı şeması değiştirilmez ve ortak giderler bloklara dağıtılmaz (`block_expense_supported=false`).
- **Tarayıcı QA & Fiziksel Kabul:** `360×800`, `390×844` ve `430×932` genişliklerde 3 rol için taşmasız ve kırpılmasız doğrulandı; ayrıca Redmi 10A (Android 11) üzerinde temel blok analizi, dönem/blok/durum/arama filtreleri, onay + manuel tahsilat sonrası anlık güncelleme ve rol izolasyonu doğrulandı.

---

## 11. Veri Analizi, Gider Tahmin Modeli ve Jupyter Notebook (Geliştirici B)

- **`data/ornek.csv`:** 24 ardışık aylık (`2025-01` .. `2026-12`) yapay site finansal toplamları (kuruş tam sayı; canlı SQLite demo veritabanından bağımsız akademik veri kümesidir).
- **`src/veri.py`:** Eksik kolon, geçersiz `YYYY-MM`, tekrar dönem, eksik değer ve negatif tutarları sessizce silmeden `ValueError` ile raporlar; veriyi kronolojik sıralar.
- **`src/model.py`:** `GiderTahminModeli(window=3)` son 3 geçerli ayın hareketli ortalamasını `Decimal` hassasiyetiyle hesaplar.
- **`notebooks/kesif.ipynb` (Gerçek Çıktılar — İlk 18 ay eğitim, son 6 ay veri sızıntısız test):**
  - `GiderTahminModeli (window=3)` Test MAE: **`2.233,33 TL`**
  - Naive Baseline (önceki ay) Test MAE: **`1.391,67 TL`**
  - `2027-01` Dönemi Gider Tahmini: **`63.766,67 TL`** (`6.376.667 kuruş`)

---

## 12. Android APK Süreci ve Doğrulanan Nihai APK

APK derlemesi yalnızca `mobile/` kaynakları kullanılarak (sunucu ve pandas/matplotlib paketleri hariç) saf ASCII bir staging dizininde `flet build apk` ile gerçekleştirilir; `.apk` dosyaları `.gitignore` ile Git dışında tutulur.

- **Nihai Önceki Sürüm Dosyası (`main`):** `MobilSiteYonetim-v1.0.0-final-37b03c0.apk` (`146.485.422 bayt`, Git dışında)
  - **Kaynak Dal / Commit:** `integration/merge-a-b` @ `37b03c032957888e57c8eedec0d0c87b8b95e861`
  - **SHA-256:** `4574E6D65371D2AA9E1476DDE811C6343FF24482E3E7A8292B9B8A610540C165` *(Redmi 10A Android 11 üzerinde doğrulandı)*
- **Yeni Özellik Sürümü (`feat/admin-analytics` — 2026-12-17):** `MobilSiteYonetim-v1.0.0-admin-analytics.apk` (`146.506.134 bayt` / `~139,72 MB`, Git dışında)
  - **Paket Kimliği / Sürüm:** `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi` / `1.0.0` (`versionCode: 1`, `minSdkVersion: 24`, `targetSdkVersion: 36`)
  - **İzinler:** `android.permission.INTERNET` (+ Android/Flutter sistem ağ/alıcı izinleri; kamera/konum/depolama izni yok)
  - **SHA-256:** `F6E7BC953A46084ED0BB318E7C44E41196BE3B3177F8AB86035B8452BC6D91D2`
  - **İmza Doğrulaması (`apksigner 36.0.0`):** `Verifies` (APK Signature Scheme v2, Debug Sertifika SHA-256: `9ff4c8ebdac5d8b308c5fa402746f1a2e31250cd69d67bb984ccb3bed062fac5` — Geliştirici A tarafından önceki çalışan `37b03c0` APK ile birebir aynı v2 sertifika parmak izi, boyut ve SHA-256 bağımsız olarak doğrulandı; Windows Defender taramasında tehdit bulunmadı)
  - **Fiziksel Cihaz Doğrulaması ve Sınırlamalar:** Önceki `37b03c0` sürümü **Redmi 10A (Android 11)** üzerinde doğrulandı. Yeni `MobilSiteYonetim-v1.0.0-admin-analytics.apk` üzerinde Büşra tarafından Redmi 10A'da kurulum, giriş, `Blok Analizi & Borç`, filtreler, ödeme onayı + manuel tahsilat, rol izolasyonu ve bağlantı kesintisi kabul testleri tamamlandı; ancak fiziksel QR okutma, Android PDF paylaşımı, yeni ödeme reddi/dekont/talep/duyuru senaryoları yeni APK üzerinde tekrar edilmedi. Ayrıca APK derleme zamanı (`2026-12-17 20:22:55`) commit `ed05d2d` saatinden (`20:39:22`) ~16 dakika önce olduğundan derleme-içi commit SHA damgası bulunmamakta ve Büşra'nın makinesinde `apksigner` kurulu olmadığından yerel kriptografik imza doğrulaması tekrar edilmemiştir (ayrıntılar: [`docs/TEST_RAPORU.md`](docs/TEST_RAPORU.md)). PR #4 (`feat/admin-analytics` → `dev`) henüz birleştirilmemiştir.

---

## 13. Otomatik Testler ve GitHub Actions CI

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) iş akışı Ubuntu üzerinde Python 3.12, Türkçe DejaVu fontu ve `requirements.txt` bağımlılıklarını kurarak tüm backend, iletişim, veri analizi, model ve entegrasyon testlerini otomatik yürütür. Güncel `feat/admin-analytics` (`ed05d2d`) dalında izole yerel doğrulama **67 passed, 0 failed, 0 skipped** (`124.17 s`) ve GitHub Actions CI Run `#50117392121` **`success`** olarak doğrulanmıştır (ayrıntılar: [`docs/TEST_RAPORU.md`](docs/TEST_RAPORU.md)).

---

## 14. Geliştirici Katkıları ve Geliştirme Günlüğü

- **Geliştirici A — Büşra (`BSakarya001`, `feat/devA-backend`):** Merkezi FastAPI backend, 12 tabloluk SQLite şeması, idempotent demo seed, SQLite Online Backup/Restore, Argon2 + HS256 JWT + rol/daire yetkilendirmesi, aidat/ödeme/finans iş kuralları, Türkçe ReportLab QR kodlu PDF makbuz + merkezi doğrulama, 24 backend/güvenlik/QR testi, GitHub Actions CI, backend/API/DB dokümantasyonu ve `feat/admin-analytics` için bağımsız izole kabul/regresyon/APK bütünlük/Redmi 10A doğrulaması.
- **Geliştirici B — Solin (`solinss`, `feat/devB-mobile` & `feat/admin-analytics`):** Flet 1.1.4 mobil istemci (`main.py`, `mobile/`), 10 rol bazlı ekran ve koyu UI tasarım sistemi, `SiteApiClient`, arıza/duyuru iletişim API'si (`src/api_iletisim.py`), yöneticiye özel blok bazlı aidat/borç analiz modülü (`src/api_analiz.py` + `odemeler.py` + 7 test), `data/ornek.csv`, `src/veri.py`, `src/model.py`, `notebooks/kesif.ipynb`, 21 veri/model/iletişim testi, 360/390/430 px tarayıcı QA ve Android APK derlemeleri.
- **Geliştirme Günlüğü:** Gerçek tarihli ortak kayıtlar için bkz. [`docs/GELISTIRME_GUNLUGU.md`](docs/GELISTIRME_GUNLUGU.md).

---

## 15. Bilinen Sınırlamalar ve Kaynaklar

- **Bilinen Sınırlamalar:** `docs/ekranlar/` klasörüne fiziksel cihaz ekran görüntülerinin eklenmesi isteğe bağlı sunum iyileştirmesi olarak bırakılmıştır. Mevcut hız sınırlayıcı tek sunuculu bellek içi yapıdadır; onaylı ödemelerin ters işlemi (iptal/iade) MVP dışındadır. Üretim/dış ağda ters vekil arkasında HTTPS zorunludur.
- **Kaynaklar:** FastAPI (https://fastapi.tiangolo.com/), Pydantic v2 (https://docs.pydantic.dev/), Python `sqlite3` (https://docs.python.org/3/library/sqlite3.html), ReportLab (https://www.reportlab.com/), PyJWT (https://pyjwt.readthedocs.io/), pwdlib/Argon2 (https://frankie567.github.io/pwdlib/), Flet (https://flet.dev/docs/), [`docs/ANA_TEKNIK_SARTNAME.md`](docs/ANA_TEKNIK_SARTNAME.md).
