# mobil-site-yonetim-sistemi

Python, Flet, FastAPI ve SQLite tabanlı; aidat, daire, gelir-gider yönetimi, QR kodlu makbuz ve finansal analiz özelliklerine sahip **Mobil Site Yönetim Sistemi**.

> **Proje Durumu (2026-12-12):** Geliştirici A (Büşra — `BSakarya001`) sorumluluğundaki merkezi FastAPI backend, SQLite veritabanı, kimlik/yetki güvenliği, aidat/ödeme/finans iş kuralları, Türkçe QR kodlu PDF makbuz ve merkezi doğrulama sistemi, otomatik testler (`24 passed`), CI iş akışı ve backend dokümantasyonu tamamlanmıştır. Geliştirici B (Solin — `solinss`) sorumluluğundaki Flet mobil arayüzü, Android APK üretimi, arıza/duyuru API uç noktaları ve CSV/EDA/tahmin modeli çalışmaları `feat/devB-mobile` dalında sürdürülecektir.

---

## 1. Proje Adı

**Mobil Site Yönetim Sistemi** (`mobil-site-yonetim-sistemi`)

## 2. Proje Özeti

Bu proje, bir konut sitesindeki aidat tahakkuku, ödeme bildirimi, yönetici onay/reddi, gelir-gider takibi, finansal raporlama, QR kodlu PDF tahsilat makbuzu üretimi ve merkezi belge doğrulaması süreçlerini tek bir merkezi sunucu üzerinden yöneten, tamamen Python tabanlı bir istemci-sunucu sistemidir.

## 3. Problem Tanımı

Konut sitelerinde aidat takibi, kısmi ödemeler, banka dekontlarının kontrolü, kasa bakiyesi hesaplama ve makbuz doğrulama işlemleri çoğunlukla dağınık tablolarda veya mesajlaşma uygulamalarında yürütülmektedir. Bu durum çift kayıt, hatalı borç bakiyesi, yetkisiz veri erişimi ve şeffaflık eksikliğine yol açmaktadır.

## 4. Projenin Amacı

- Site yöneticisinin blokları, daireleri, sakinleri, aylık aidatları, tahsilatları ve gelir-giderleri hatasız ve denetlenebilir biçimde yönetmesini sağlamak,
- Site sakininin yalnızca kendi dairesine ait borçları görmesini, havale/EFT ödeme bildirimi ile dekont yüklemesini ve onaylanan ödemeler için QR kodlu PDF tahsilat makbuzu almasını sağlamak,
- Denetçinin finansal kayıtları değiştirme yetkisi olmadan salt okunur biçimde inceleyebilmesini sağlamak,
- Üretilen her makbuzun telefon kamerasıyla okutulan gerçek bir QR kod üzerinden merkezi sunucuda doğrulanabilmesini sağlamaktır.

## 5. Projenin Kapsamı

| Modül / Özellik | Sorumlu | Durum |
|---|---|---|
| Merkezi FastAPI backend, Swagger/OpenAPI ve sağlık kontrolü | Geliştirici A | **Tamamlandı** |
| 12 tabloluk SQLite veritabanı, şema sürümü, idempotent seed, yedek/geri yükleme | Geliştirici A | **Tamamlandı** |
| Argon2 parola özetleme, HS256 JWT, 3 rol ve daire bazlı yetkilendirme | Geliştirici A | **Tamamlandı** |
| Blok, daire, sakin (malik/kiracı) ve geçmiş ilişki yönetimi | Geliştirici A | **Tamamlandı** |
| Toplu aidat tahakkuku, borç durumu (`PAID`/`OVERDUE`/`PARTIAL`/`UNPAID`) | Geliştirici A | **Tamamlandı** |
| Ödeme bildirimi, güvenli dekont yükleme, atomik onay/red, manuel ödeme | Geliştirici A | **Tamamlandı** |
| Gelir-gider defteri, kasa bakiyesi, tahsilat oranı, aylık karşılaştırma | Geliştirici A | **Tamamlandı** |
| ReportLab Türkçe QR kodlu PDF makbuz ve merkezi doğrulama (JSON + HTML) | Geliştirici A | **Tamamlandı** |
| Otomatik backend testleri (`pytest`) ve GitHub Actions CI | Geliştirici A | **Tamamlandı** |
| Arıza/talep ve duyuru API (`src/api_iletisim.py`) — DB ve router altyapısı hazır | Geliştirici B | **Bekliyor** |
| Flet Android mobil istemci (`main.py`, `mobile/`), fiziksel telefon QR testi ve APK | Geliştirici B | **Bekliyor** |
| Örnek CSV, veri temizleme, gider tahmin modeli ve keşif notebook (`kesif.ipynb`) | Geliştirici B | **Bekliyor** |

> **Kapsam Dışı:** Gerçek banka/sanal POS entegrasyonu, gerçek para transferi, yasal e-fatura düzenleme ve otomatik hukuki gecikme faizi MVP kapsamında değildir.

## 6. Kullanılan Teknolojiler

- **Programlama Dili:** Python
- **Backend API:** FastAPI + Uvicorn + Pydantic v2
- **Veritabanı:** SQLite 3 (Python standart `sqlite3` modülü — ORM kullanılmadan parametreli SQL)
- **Güvenlik ve Kimlik:** `PyJWT` (HS256), `pwdlib[argon2]` (`argon2-cffi`)
- **PDF ve QR Kod:** `ReportLab` (Türkçe TrueType font + yerleşik `QrCodeWidget`)
- **Dosya Yükleme ve Yapılandırma:** `python-multipart`, `python-dotenv`, `tzdata`
- **Test ve CI:** `pytest`, `httpx` (FastAPI `TestClient`), GitHub Actions
- **Mobil İstemci (Geliştirici B):** Flet + HTTPX

## 7. Teknoloji Sürümleri

Aşağıdaki sürümler Windows üzerinde **Python 3.12.10** ile `.venv` ortamında kurularak gerçek testlerle doğrulanmış ve [`requirements.txt`](requirements.txt) dosyasına sabitlenmiştir:

| Paket / Araç | Doğrulanan Sürüm |
|---|---|
| Python | `3.12.10` |
| `fastapi` | `0.168.0` |
| `uvicorn` | `0.56.0` |
| `pydantic` | `2.14.4` |
| `PyJWT` | `2.15.1` |
| `pwdlib[argon2]` | `0.4.2` |
| `argon2-cffi` | `25.1.0` |
| `python-multipart` | `0.0.34` |
| `python-dotenv` | `1.2.4` |
| `reportlab` | `5.1.3` |
| `httpx` | `0.29.0` |
| `tzdata` | `2026.6` |
| `pytest` | `9.2.0` |

## 8. Teknoloji Seçimlerinin Gerekçeleri

- **FastAPI + Pydantic:** Otomatik girdi doğrulama, `StrictInt` ile `float` engelleme ve yerleşik Swagger/OpenAPI dokümantasyonu sunar.
- **Doğrudan `sqlite3`:** Düşük donanımlı geliştirme bilgisayarında ek veritabanı sunucusu veya Docker gerektirmeden `BEGIN IMMEDIATE` atomik kilitleme, `FOREIGN KEY`, `UNIQUE`, `CHECK` kısıtları ve `Connection.backup()` online yedekleme sağlar.
- **Argon2 + HS256 JWT:** Modern parola özetleme standardı Argon2 ile kaba kuvvet saldırılarına karşı direnç; sabit HS256 algoritmalı kısa ömürlü JWT ile durumsuz API oturumu sağlar.
- **ReportLab:** Ek sistem ikilisi veya harici QR kütüphanesi gerektirmeden hem Türkçe TrueType PDF hem de gerçek taranabilir vektörel QR kod üretir.

## 9. Sistem Mimarisi

Sistem **tek merkezi istemci-sunucu** mimarisiyle tasarlanmıştır. Mobil cihazlar (Yönetici, Sakin, Denetçi) yerel SQLite veritabanı tutmaz; tüm veri okuma, yazma, ödeme onayı ve dosya indirme işlemleri merkezi FastAPI sunucusu üzerinden gerçekleşir. Dekont görselleri ve PDF makbuzlar herkese açık statik dizinde değil, yalnızca yetkili API uç noktalarından erişilebilen özel `runtime/private_files/` dizininde saklanır.

## 10. Mermaid Mimari Diyagramı

```mermaid
flowchart TD
    Y[Yönetici — Flet Android] --> API[FastAPI Merkezi Sunucu /api/v1]
    S[Site Sakini — Flet Android] --> API
    D[Denetçi — Flet Android] --> API
    CAM[Telefon Kamerası / Tarayıcı] -->|GET /verify/receipts/token| API
    API --> AUTH[Kimlik, JWT, Rol ve Daire Yetkisi]
    AUTH --> SRV[İş Kuralları ve Atomik Servisler]
    SRV --> DB[(Tek Merkezi SQLite — WAL)]
    SRV --> PDF[ReportLab QR PDF Üretici]
    SRV --> FILES[Özel Dekont ve PDF Deposu]
```

## 11. Proje Klasör Yapısı

Hocamızın istediği temel Python proje iskeleti ve teknik şartnamedeki genişletilmiş modüler yapı korunmuştur:

```text
mobil-site-yonetim-sistemi/
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── data/
│   └── ornek_daireler.csv                # [A] Örnek daire veri seti
├── src/
│   ├── __init__.py                       # [A] Paket tanımı
│   ├── utils.py                          # [A] Yapılandırma, para/tarih, dosya güvenliği, log
│   ├── db.py                             # [A] SQLite şema, transaction, seed, online backup
│   ├── security.py                       # [A] Argon2, JWT, rol/daire yetkisi, hız sınırı
│   ├── schemas.py                        # [A] Pydantic v2 istek/yanıt modelleri
│   ├── fatura.py                         # [A] Türkçe QR kodlu PDF ve doğrulama HTML sayfası
│   ├── services.py                       # [A] Site, aidat, ödeme, finans ve doğrulama kuralları
│   └── api.py                            # [A] FastAPI uç noktaları ve hata yönetimi
├── tests/
│   ├── conftest.py                       # [A] Geçici DB ve dosya dizini test fixture'ları
│   ├── test_auth.py                      # [A] Kimlik, JWT, yetki, SQLi testleri
│   ├── test_finans.py                    # [A] Site, aidat, ödeme, eş zamanlı onay, rollback, yedek
│   ├── test_makbuz_qr.py                 # [A] PDF, Türkçe font, QR doğrulama, gizlilik, regenerate
│   └── test_api.py                       # [A] Sağlık, Swagger, dekont dosya güvenliği, path traversal
├── docs/
│   ├── ANA_TEKNIK_SARTNAME.md            # [O] Ana teknik şartname (v1.1)
│   ├── API_SOZLESMESI.md                 # [O] API uç noktaları, şemalar ve hata kodları
│   ├── VERITABANI.md                     # [A] Tablo sözlüğü, ER diyagramı, yedekleme
│   ├── GELISTIRICI_B_ENTEGRASYON_REHBERI.md # [A] Geliştirici B için entegrasyon rehberi
│   ├── GELISTIRME_GUNLUGU.md             # [O] Gerçek geliştirme günlüğü
│   └── TEST_RAPORU.md                    # [O] Gerçek otomatik test raporu
└── .github/
    └── workflows/
        └── tests.yml                     # [A] GitHub Actions otomatik Pytest CI
```

> **Not:** `main.py`, `data/ornek.csv`, `src/veri.py`, `src/model.py`, `src/api_iletisim.py`, `tests/test_veri.py`, `notebooks/kesif.ipynb` ve `mobile/` klasörü Geliştirici B'nin sorumluluğundadır ve Geliştirici A tarafından oluşturulmamıştır/değiştirilmemiştir.

## 12. Dosyaların Görevleri

- [`src/utils.py`](src/utils.py): `.env` yapılandırması, `float` yasaklı `tl_to_kurus`/`kurus_to_tl_str`, tarih doğrulama, JPEG/PNG magic-byte doğrulaması, yol geçişi korumalı `safe_private_path`, güvenli loglama ve `AppError`.
- [`src/db.py`](src/db.py): 12 tabloluk SQLite şeması (`PRAGMA user_version=1`), `BEGIN IMMEDIATE` atomik transaction yöneticisi, tekrar çalıştırılabilir `--init-demo` seed ve `sqlite3.Connection.backup()` yedekleme/geri yükleme CLI'ı.
- [`src/security.py`](src/security.py): Argon2 parola özetleme, HS256 JWT üretimi/doğrulaması, `get_current_user`, `require_roles`, `ensure_apartment_access` ve kayan pencere hız sınırlayıcı.
- [`src/schemas.py`](src/schemas.py): `extra="forbid"` ve `StrictInt` doğrulamalı Pydantic v2 modelleri.
- [`src/fatura.py`](src/fatura.py): Türkçe TrueType fontlu A4 kurumsal PDF tahsilat makbuzu, gerçek ReportLab QR kod çizimi ve Türkçe doğrulama HTML sayfası.
- [`src/services.py`](src/services.py): Tüm iş kuralları, atomik ödeme onayı, gelir-gider ve özet rapor hesaplamaları.
- [`src/api.py`](src/api.py): FastAPI uygulaması, ortak hata yakalayıcılar, CORS, akışlı dosya boyutu sınırı ve Geliştirici B'nin `api_iletisim.router` otomatik bağlantı noktası.

## 13. Python Kurulum Gereksinimleri

- **Python 3.12** (doğrulanan sürüm: `3.12.10`)
- **Git** (sürüm kontrolü için)
- **İşletim Sistemi:** Windows 10/11 (PowerShell) veya Linux/macOS. Android emülatörü, Docker veya harici DB sunucusu gerekmez.

## 14. GitHub Clone İşlemleri

```powershell
git clone https://github.com/BSakarya001/mobil-site-yonetim-sistemi.git
cd mobil-site-yonetim-sistemi
git checkout feat/devA-backend
```

## 15. Sanal Ortam Kurulumu

Windows'ta PowerShell güvenlik politikasını değiştirmeden doğrudan `.venv\Scripts\python.exe` kullanılır:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

## 16. Bağımlılıkların Kurulması

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 17. Ortam Değişkenleri

[` .env.example`](.env.example) dosyasını `.env` olarak kopyalayıp yerel değerlerinizi girin (gerçek `.env` Git'e yüklenmez):

```powershell
Copy-Item .env.example .env
# Güçlü rastgele JWT_SECRET üretmek için:
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Önemli değişkenler: `JWT_SECRET`, `TOKEN_MINUTES`, `DB_PATH`, `PRIVATE_FILES_DIR`, `BACKUP_DIR`, `VERIFY_BASE_URL` (fiziksel telefon için `localhost` yerine PC'nin yerel IP adresi veya üretimde HTTPS URL), `DEMO_ADMIN_PASSWORD`, `DEMO_RESIDENT_PASSWORD`, `DEMO_AUDITOR_PASSWORD`.

## 18. Veritabanının Hazırlanması

```powershell
# Yalnızca boş tabloları oluşturmak için:
.\.venv\Scripts\python.exe -m src.db --init-only
```

## 19. Demo Verilerin Oluşturulması

Tekrar çalıştırılabilir (idempotent) yapay demo verileri oluşturmak için:

```powershell
.\.venv\Scripts\python.exe -m src.db --init-demo
```

Bu komut 4 yapay kullanıcı (`admin@ornek.site`, `sakin1@ornek.site`, `sakin2@ornek.site`, `denetci@ornek.site`), 2 blok, 4 daire, 2 sakin ilişkisi, 2 dönemlik aidat tahakkuku, örnek açılış bakiyesi/giderler ve 1 örnek duyuru oluşturur. İkinci kez çalıştırıldığında çift kayıt üretmez.

## 20. Backend Çalıştırma

```powershell
# Yerel masaüstü geliştirme:
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000

# Aynı Wi-Fi'deki fiziksel Android telefon testi için (yalnız yapay demo verisiyle):
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 0.0.0.0 --port 8000
```

> **Üretim Ortamı Güvenlik Notu:** Dış ağda veya gerçek kullanımda ters vekil (Nginx/Caddy) arkasında **HTTPS (TLS)** zorunludur; yerel HTTP yalnızca izole geliştirme ağında yapay verilerle kullanılmalıdır.

## 21. Swagger Kullanımı

Sunucu çalışırken tarayıcıda `http://127.0.0.1:8000/docs` adresini açın:
1. `POST /api/v1/auth/login` uç noktasına JSON `email` ve `password` göndererek `access_token` alın.
2. Sağ üstteki **Authorize** düğmesine tıklayıp aldığınız token'ı HTTP Bearer alanına yapıştırın.
3. Tüm yetkili uç noktaları doğrudan Swagger üzerinden test edebilirsiniz.

## 22. Kullanıcı Rolleri

| Rol | Kod | Özet Yetki |
|---|---|---|
| Yönetici | `ADMIN` | Blok, daire, sakin, toplu aidat, ödeme onay/red, manuel tahsilat, gelir-gider, raporlar, PDF yeniden üretim |
| Site Sakini | `RESIDENT` | Yalnız kendi aktif dairelerinin borçları, ödeme bildirimi, dekont, makbuz PDF'i ve kişisel özet |
| Denetçi | `AUDITOR` | Salt okunur borç, tahsilat, gelir-gider, finansal özet ve makbuz inceleme (yazma yasak) |

## 23. Yetkilendirme Sistemi

- Parolalar **Argon2** ile özetlenir; düz metin parola asla saklanmaz veya loglanmaz.
- JWT sabit **HS256** algoritmasıyla imzalanır; `alg: none` ve algoritma karmaşası saldırıları reddedilir.
- Token içinde yalnızca `sub` (kullanıcı ID), `iat`, `exp` ve `jti` yer alır. Her istekte kullanıcının güncel rolü, `active` durumu ve aktif daire ilişkileri SQLite'tan yeniden doğrulanır.
- Sakinlerin başka dairelere ait borç, dekont veya makbuzlara erişim denemeleri bilgi sızıntısını önlemek için `404` ile reddedilir.

## 24. Veritabanı Tabloları

12 ilişkisel tablo (`PRAGMA foreign_keys = ON`, `PRAGMA user_version = 1`): `users`, `blocks`, `apartments`, `apartment_residents`, `dues`, `payment_requests`, `payments`, `financial_transactions`, `receipts`, `tickets`, `announcements`, `audit_logs`. Ayrıntılı sütun ve kısıt sözlüğü için bkz. [`docs/VERITABANI.md`](docs/VERITABANI.md).

## 25. Mermaid ER Diyagramı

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

## 26. Aidat Tahakkuk Sistemi

Yönetici `POST /api/v1/dues/batch` ile dönem (`YYYY-MM`), son ödeme tarihi (`YYYY-MM-DD`) ve kuruş tutarı (`amount_kurus > 0`) gönderir. Sistem yalnızca aktif bloklardaki aktif dairelere tahakkuk oluşturur. `UNIQUE(apartment_id, period)` kısıtı ve ön kontrol sayesinde aynı döneme çift tahakkuk açılmaz; oluşturulan ve atlanan sayılar birlikte döndürülür.

## 27. Borç Hesaplama Mantığı

- **Kalan Borç:** `amount_kurus - SUM(onaylı payments.amount_kurus)`
- **Durum Kuralı (`Europe/Istanbul` yerel gününe göre):**
  - `kalan <= 0` → `PAID`
  - `kalan > 0` ve `due_date < bugün` → `OVERDUE` (`OVERDUE`, kısmi ödemeye göre önceliklidir; ödenen tutar ayrı alanda gösterilir)
  - `kalan > 0` ve `ödenen > 0` → `PARTIAL`
  - Diğer durumlarda → `UNPAID`

## 28. Ödeme Bildirim Sistemi

Site sakini `POST /api/v1/payment-requests` uç noktasına `multipart/form-data` ile borç ID, tutar, banka havale referansı ve isteğe bağlı JPEG/PNG dekont görseli gönderir. **Onay bekleyen (`PENDING`) bildirimler borcu düşürmez ve kasaya gelir yazmaz.**

## 29. Ödeme Onayı ve Reddi

- **Onay (`POST /api/v1/payment-requests/{id}/approve`):** `BEGIN IMMEDIATE` atomik transaction içinde bildirim durumu ve güncel kalan borç yeniden kontrol edilir; ödeme kaydı, gelir hareketi, makbuz kaydı (benzersiz seri no + QR doğrulama kodu) ve audit log tek işlemde kaydedilir. Eş zamanlı iki onay isteğinden yalnızca biri başarılı olur, diğeri `409` alır.
- **Ret (`POST /api/v1/payment-requests/{id}/reject`):** En az 3 karakterlik gerekçe zorunludur; borç ve kasa değişmez, sakin yeni bildirim gönderebilir.

## 30. Kısmi ve Tam Ödeme

Örnek akış: 1.500,00 TL (`150000` kuruş) aidata 500,00 TL (`50000` kuruş) bildirim gönderilir. Onay sonrası kalan borç 1.000,00 TL (`PARTIAL`), kasa +500,00 TL olur. Kalan 1.000,00 TL ödendiğinde borç `0` ve durum `PAID` olur. Kalan borcu aşan fazla ödemeler `400 AMOUNT_EXCEEDS_REMAINING` ile engellenir.

## 31. Finansal Hesaplama Kuralları

- Para tutarlarında **`float` kesinlikle kullanılmaz**; DB'de kuruş tam sayı (`int`), dönüşüm ve oran hesaplarında `Decimal` (`ROUND_HALF_UP`) kullanılır.
- Sıfır ve negatif tutarlar hem Pydantic (`StrictInt`, `gt=0`) hem SQLite `CHECK(amount_kurus > 0)` düzeyinde reddedilir.
- Aidat tahakkuku tek başına kasa geliri sayılmaz; yalnız onaylı tahsilatlar `financial_transactions` tablosuna `INCOME` olarak işlenir.
- Finansal kayıtlar fiziksel olarak silinmez.

## 32. Gelir-Gider Yönetimi

Yönetici `POST /api/v1/transactions` ile manuel gelir/gider kaydeder; Yönetici ve Denetçi `GET /api/v1/transactions` üzerinden yön (`INCOME`/`EXPENSE`), kategori ve tarih aralığı (`date_from`, `date_to`) filtreleriyle listeler.

## 33. Finansal Raporlar

- `GET /api/v1/reports/summary` (`ADMIN`, `AUDITOR`): Toplam gelir, toplam gider, net kasa bakiyesi (`gelir - gider`), dönem/genel aidat tahakkuku, tahsil edilen aidat, kalan borç, tahsilat oranı (sıfır paydada `N/A`), bekleyen bildirim sayısı ve aylık gelir-gider karşılaştırması.
- `GET /api/v1/reports/my-summary` (`RESIDENT`): Sakinin kendi aktif dairelerine ait toplam borç, ödenen tutar, kalan borç, gecikmiş borç sayısı ve bekleyen bildirim sayısı.

## 34. PDF Makbuz Üretimi

[`src/fatura.py`](src/fatura.py) ReportLab kullanarak kurumsal A4 **Tahsilat Makbuzu — Akademik Demo** belgesi üretir. Belgede site adı, benzersiz makbuz seri no (`MKB-YYYY-000001`), işlem tarihi, blok/daire, aidat dönemi, ödeyen adı, tutar, açıklama ve gerçek QR kod bulunur. Windows (`arial.ttf`) ve Linux/CI (`DejaVuSans.ttf`) için TrueType font kaydıyla Türkçe karakterler (`ç, ğ, ı, İ, ö, ş, ü`) sorunsuz işlenir. PDF üretimi DB commit sonrası yapılır; disk/yazma hatası olursa ödeme tekrarlanmaz, `POST /api/v1/receipts/{id}/regenerate` ile aynı seri no ve QR kodu korunarak yeniden üretilir.

## 35. QR Kod Üretimi

Her makbuz için `secrets.token_urlsafe(32)` ile tahmin edilemeyen ve DB'de `UNIQUE` kısıtlı doğrulama kodu üretilir. ReportLab `QrCodeWidget` ile PDF içine gerçek, telefon kamerasıyla okutulabilir vektörel QR çizilir. QR içeriği yalnızca `{VERIFY_BASE_URL}/verify/receipts/{token}` adresidir; **kişisel bilgi, telefon, daire, ödeme tutarı, JWT veya gizli anahtar içermez.**

## 36. QR Kod Doğrulama Mekanizması

- **Tarayıcı Sayfası:** `GET /verify/receipts/{token}` — Türkçe, üçüncü taraf izleme içermeyen yanıt sayfası. Geçerli (`ACTIVE`) makbuzda `200 OK` ve yalnızca **GEÇERLİ BELGE** + `receipt_no`; geçersiz veya iptal edilmiş (`REVOKED`) kayıtta `404 Not Found` ve genel **GEÇERSİZ BELGE** mesajı döner.
- **Mobil JSON Uç Noktası:** `GET /api/v1/receipts/verify/{token}` — Geçerli kayıtta `200 {"status": "VALID", "receipt_no": "MKB-..."}`, geçersiz/iptalde `404`.
- Her iki uç noktada da hız sınırı, `Cache-Control: no-store`, `Referrer-Policy: no-referrer` ve `X-Content-Type-Options: nosniff` uygulanır; doğrulama kodları loglara yazılmaz.

## 37. API Uç Noktaları

Tüm 25+ backend uç noktası, HTTP durum kodları, hata kodları ve örnek JSON gövdeleri [`docs/API_SOZLESMESI.md`](docs/API_SOZLESMESI.md) dosyasında eksiksiz belgelenmiştir.

## 38. Güvenlik Önlemleri

- Parametreli SQL sorguları ile SQL Injection koruması,
- Argon2 parola özetleme + sabit HS256 JWT + süre/pasif kullanıcı doğrulaması,
- Rol yükseltme engeli (`extra="forbid"`, rol sunucuda sabit),
- Daire bazlı erişim kontrolü ve denetçi salt-okunur izolasyonu,
- Giriş denemesi ve açık QR doğrulama hız sınırı,
- Audit log (`audit_logs`) — sır ve belge içeriği yazılmaz,
- İç hata/stack trace gizleme ve ortam değişkeni tabanlı gizli anahtar yönetimi.

## 39. Dosya Yükleme Güvenliği

Dekont yüklemesinde (`POST /api/v1/payment-requests`) dosya boyutu 64 KB parçalar halinde akışta kontrol edilerek 5 MB üzeri istekler belleği doldurmadan `413` ile kesilir. Dosya uzantısına güvenilmez; ilk baytlardan (magic bytes) gerçek JPEG veya PNG olduğu doğrulanır (`415`). Dosyalar rastgele anahtarlarla `runtime/private_files/` içine yazılır; `safe_private_path()` ile yol geçişi (`../`, tam yol) engellenir ve indirme yalnız yetkili API üzerinden yapılır.

## 40. Otomatik Testler

Tüm backend testleri geçici `tmp_path` veritabanı ve dosya dizinleriyle çalışır:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## 41. Gerçek Test Sonuçları

`2026-12-12` tarihinde Python `3.12.10` / Pytest `9.2.0` ile çalıştırılan gerçek regresyon sonucu:
- **Passed:** `24`
- **Failed:** `0`
- **Skipped:** `0`
- **Error:** `0`
- **Süre:** `22.81s`

Ayrıntılı senaryo tablosu için bkz. [`docs/TEST_RAPORU.md`](docs/TEST_RAPORU.md).

## 42. GitHub Actions

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) iş akışı `main`, `dev` ve `feat/devA-backend` dallarına yapılan her `push` ve `pull_request` olayında Ubuntu üzerinde Python 3.12 kurar, `requirements.txt` bağımlılıklarını yükler ve `pytest -v` çalıştırır.

## 43. Yedekleme ve Geri Yükleme

WAL kipindeki SQLite veritabanı için güvenli online yedekleme ve bütünlük kontrollü geri yükleme:

```powershell
.\.venv\Scripts\python.exe -m src.db --backup runtime\backups\site_yedek.db
.\.venv\Scripts\python.exe -m src.db --restore runtime\backups\site_yedek.db
```

## 44. Karşılaşılan Sorunlar

1. Geliştirme bilgisayarında kurulu Python yoktu (yalnızca Windows Store yer tutucusu mevcuttu).
2. ReportLab'in standart Helvetica fontu Türkçe karakterleri desteklemiyordu.
3. Starlette 1.10 / FastAPI `TestClient`, `httpx` kullanımı hakkında 1 adet deprecation uyarısı üretti.

## 45. Sorunların Çözüm Yöntemleri

1. Kullanıcı onayıyla resmî Python 3.12.10 (`--scope user`) kurulup tüm paketler izole `.venv` ortamına alındı.
2. `src/fatura.py` içinde Windows (`arial.ttf`) ve Linux (`DejaVuSans.ttf`) için otomatik TrueType font kaydı uygulandı.
3. Uyarı testleri etkilemediği için kayıt altına alındı; tüm 24 test başarıyla geçti.

## 46. Geliştirici A'nın Gerçek Katkıları

**Geliştirici A — Büşra (`BSakarya001`), Dal: `feat/devA-backend`:**
- Backend altyapısı, yapılandırma, 12 tabloluk SQLite veritabanı, idempotent demo seed ve online yedekleme (`src/utils.py`, `src/db.py`),
- Argon2 + JWT kimlik doğrulama, rol/daire yetkilendirmesi ve hız sınırlama (`src/security.py`),
- Pydantic v2 şemaları, site/aidat/ödeme/gelir-gider/rapor iş kuralları ve FastAPI uç noktaları (`src/schemas.py`, `src/services.py`, `src/api.py`),
- Türkçe QR kodlu PDF makbuz üretimi ve merkezi doğrulama sayfası/API'si (`src/fatura.py`),
- 24 otomatik güvenlik/finans/QR/API testi (`tests/`), GitHub Actions CI (`.github/workflows/tests.yml`) ve backend teknik dokümantasyonu (`docs/`, `README.md`).

## 47. Geliştirici B ile Entegrasyon

Geliştirici B (Solin — `solinss`) için:
- `tickets` ve `announcements` tabloları `src/db.py` içinde hazırdır.
- `src/api.py`, `src/api_iletisim.py` eklendiğinde `router` nesnesini otomatik olarak `/api/v1` altına bağlar.
- Ortak kimlik/yetki/DB yardımcıları, örnek istekler ve Flet + HTTPX bağlantı adımları [`docs/GELISTIRICI_B_ENTEGRASYON_REHBERI.md`](docs/GELISTIRICI_B_ENTEGRASYON_REHBERI.md) dosyasında ayrıntılı olarak açıklanmıştır.

## 48. Geliştirme Günlüğü

Gerçek tarihe (`2026-12-12`) dayalı ayrıntılı kayıtlar [`docs/GELISTIRME_GUNLUGU.md`](docs/GELISTIRME_GUNLUGU.md) dosyasında tutulmaktadır.

## 49. Bilinen Eksiklikler ve Sınırlamalar

- **Geliştirici B kapsamındaki çalışmalar henüz tamamlanmamıştır:** Flet mobil uygulama (`main.py`, `mobile/`), Android APK derlemesi, `src/api_iletisim.py`, `data/ornek.csv`, `src/veri.py`, `src/model.py`, `tests/test_veri.py` ve `notebooks/kesif.ipynb` Geliştirici B'nin `feat/devB-mobile` dalında geliştirilecektir.
- **Fiziksel Android QR Okutma:** PDF içindeki gerçek QR kod üretimi ve merkezi doğrulama API/HTML sayfası otomatik testlerle doğrulanmıştır; fiziksel Android telefon kamerasıyla canlı okutma testi mobil istemci entegrasyonunda Geliştirici B tarafından yapılacaktır.
- **Hız Sınırlama:** Mevcut hız sınırlayıcı tek sunuculu bellek içi yapıdadır; çok sunuculu üretim ortamında paylaşımlı bir hız sınırlama katmanı önerilir.
- **Finansal Ters İşlem:** Onaylanan ödemelerin iptali/ters kaydı MVP kapsamında değildir.

## 50. Kullanılan Kaynaklar

- FastAPI Resmî Dokümantasyonu: https://fastapi.tiangolo.com/
- Pydantic v2 Dokümantasyonu: https://docs.pydantic.dev/
- Python `sqlite3` Resmî Dokümantasyonu: https://docs.python.org/3/library/sqlite3.html
- ReportLab Kullanıcı Kılavuzu: https://www.reportlab.com/docs/reportlab-userguide.pdf
- PyJWT Dokümantasyonu: https://pyjwt.readthedocs.io/
- pwdlib / Argon2 Dokümantasyonu: https://frankie567.github.io/pwdlib/
- Proje Ana Teknik Şartnamesi: [`docs/ANA_TEKNIK_SARTNAME.md`](docs/ANA_TEKNIK_SARTNAME.md)
