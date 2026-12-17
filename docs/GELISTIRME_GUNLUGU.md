# Geliştirme Günlüğü (Ortak — Geliştirici A & Geliştirici B)

Bu günlük yalnızca gerçek geliştirme tarihlerinde gerçekleştirilen ve doğrulanan çalışmaları kaydeder. Yapay geçmiş oluşturulmamıştır.

---

## 2026-12-12 — Geliştirici A (Büşra — `BSakarya001`)

- **Dal:** `feat/devA-backend` (son commit: `78b8e2f`)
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
  11. `.github/workflows/tests.yml` CI iş akışı (GitHub Actions Run `#48972683787` — `success`), `docs/API_SOZLESMESI.md`, `docs/VERITABANI.md`, `docs/GELISTIRICI_B_ENTEGRASYON_REHBERI.md`, `docs/TEST_RAPORU.md` ve A'dan Z'ye `README.md` hazırlandı.
- **Karşılaşılan Sorunlar ve Çözümleri:**
  - *Sorun:* Bilgisayarda yalnızca Windows Store Python yer tutucusu vardı, kurulu Python yoktu.  
    *Çözüm:* Kullanıcı onayıyla resmî Python 3.12.10 `--scope user` ile kuruldu ve tüm bağımlılıklar yalnızca `.venv` içine yüklendi.
  - *Sorun:* ReportLab'in varsayılan Helvetica fontu Türkçe karakterleri (`ç, ğ, ı, İ, ö, ş, ü`) desteklemiyor.  
    *Çözüm:* `src/fatura.py` içinde Windows (`arial.ttf`) ve Linux/CI (`DejaVuSans.ttf` / `LiberationSans`) için otomatik TrueType font keşfi ve kaydı eklendi.
  - *Sorun:* GitHub Actions Ubuntu'da doğrudan `pytest` çağrısı `src` paketini bulamadı.  
    *Çözüm:* `python -m pytest -v` kullanımına geçildi ve `fonts-dejavu-core` kontrolü eklendi (`78b8e2f` — CI yeşil).

---

## 2026-12-13 — Geliştirici B (Solin — `solinss`)

- **Dal:** `feat/devB-mobile`
- **Amaç:** Geliştirici A'nın (`origin/feat/devA-backend`) API sözleşmesini ve entegrasyon rehberini salt okunur incelemek; Python `3.12.10` ortamını eşitlemek; veri analizi/model, iletişim API'si (`src/api_iletisim.py`), 10 ekranlı Flet Android mobil uygulaması ve ilk Android APK derlemesini tamamlamak.
- **Yapılan İşler:**
  1. Ortak depo klonlandı ve çalışma dalı `feat/devB-mobile` olarak ayarlandı; Geliştirici A'nın backend kodları ve API sözleşmesi incelendi.
  2. Python `3.12.10` kurularak `.venv` ortamında `flet==1.1.4`, `httpx==0.29.0`, `pandas==3.1.2`, `matplotlib==3.11.2`, `ipykernel==7.4.0`, `nbclient==0.11.0`, `nbformat==5.11.1`, `pytest==9.2.0` doğrulandı.
  3. Veri analizi ve model modülü geliştirildi: `data/ornek.csv` (24 ardışık ay yapay veri), `src/veri.py`, `src/model.py` (`GiderTahminModeli(window=3)`, `kronolojik_degerlendir`), `tests/test_veri.py`, `tests/test_model.py` ve `notebooks/kesif.ipynb` (`nbclient` ile yürütüldü).
  4. İletişim API modülü geliştirildi: `src/api_iletisim.py` (`GET/POST /tickets`, `PATCH /tickets/{id}`, `GET/POST /announcements`) ve `tests/test_iletisim.py`.
  5. Flet 1.1.4 mobil uygulaması geliştirildi: `main.py`, `mobile/main.py`, `mobile/pyproject.toml`, `mobile/requirements.txt` ve 10 rol bazlı ekran (`mobile/site_ui/screens/*`).
  6. Temiz ASCII staging klasöründe (`C:\Users\Solin\mobil_site_apk_build`) `flet build apk` çalıştırılarak ilk APK (`138,06 MB`) üretilip `aapt2` ile doğrulandı.
- **Karşılaşılan Sorunlar ve Çözümleri:**
  - *Sorun:* Bilgisayarda Python `3.14.2` vardı; `3.12.10` ile eşitlendi.
  - *Sorun:* Flet `1.1.4` API değişiklikleri (`ElevatedButton`, `TextField.helper_text`, `page.window.width`) uyarlandı.
  - *Sorun:* Gradle Türkçe klasör yolu hatası, `mobile/` kaynaklarının ASCII dizine kopyalanmasıyla çözüldü.

---

## 2026-12-14 — Geliştirici B (Solin — `solinss`)

- **Dal:** `feat/devB-mobile`
- **Amaç:** Özgün UI/UX konsepti (kömür-siyah zemin `#1B1F22`, dumanlı gri cam kartlar `#3B4248`, buz-turkuaz vurgu `#BDDCE0`, yüzen koyu alt dock, mimari giriş görseli ve özgün logo) tasarlamak ve canlı önizlemede doğrulamak.
- **Yapılan İşler:**
  1. `mobile/assets/login_hero.jpg`, `mobile/assets/app_logo.jpg` ve `mobile/assets/icon.png` üretilip optimize edildi.
  2. `theme.py`, `components.py`, `navigation.py`, `app.py`, `screens/giris.py` ve `screens/ozet.py` yeni tasarım sistemiyle güncellendi ve canlı Flet web önizlemesinde (`127.0.0.1:8550`) doğrulandı.

---

## 2026-12-15 — Geliştirici B (Solin — `solinss`)

- **Dal:** `feat/devB-mobile` (tarihsel not: kayıt sırasında yerel çalışmada yazılmış, ardından `521d62b` ve `0f0fdb2` commit'leriyle GitHub'a yüklenip PR #1 açılmıştır)
- **Yapılan İşler:**
  1. İzole demo veritabanında 14 senaryolu canlı API E2E testi (**14/14 BAŞARILI**) ve `360/390/430 px` tarayıcı QA doğrulaması tamamlandı.
  2. Son arayüz tasarımı ve tüm QA düzeltmeleriyle nihai Android APK (`MobilSiteYonetim-v1.0.0.apk`, `139,69 MB`, `targetSdkVersion: 36`, SHA-256: `2F9D1FA34AFA7D804C5970D33618CED4B7132A261F8D12D40659FD4ABAC66037`) üretilip `aapt2` ile doğrulandı.
  3. `.gitignore`, `docs/TEST_RAPORU.md`, `docs/GELISTIRME_GUNLUGU.md` ve `README.md` güncellendi.

---

## 2026-12-15 — Kontrollü Entegrasyon (`integration/merge-a-b`)

- **Dal:** `integration/merge-a-b` (`origin/dev` @ `69f6c9f` tabanından oluşturuldu; `main`, `dev`, `feat/devA-backend`, `feat/devB-mobile` orijinal SHA'larında korundu)
- **Yapılan İşler:**
  1. Birleştirme öncesi `runtime\backups\pre_merge_20261215_161500\repo_backup.bundle` (`621.502 bayt`, 8 ref) oluşturuldu ve `git bundle verify` ile doğrulandı; `.venv` öncesi paket listesi kaydedildi.
  2. `origin/feat/devA-backend` (`78b8e2f`) ve `origin/feat/devB-mobile` (`0f0fdb2`) birleştirildi (`b9fb51e`); 3 dokümantasyon çakışması (`README.md`, `docs/GELISTIRME_GUNLUGU.md`, `docs/TEST_RAPORU.md`) iki geliştiricinin tüm katkıları korunarak çözüldü.
  3. `src/api.py` içindeki `api_iletisim` router yüklemesi sessiz `except ImportError` yerine doğrudan import ile sıkılaştırıldı.
  4. Kök `requirements.txt` `-r mobile/requirements.txt`, `pandas==3.1.2`, `matplotlib==3.11.2`, `ipykernel==7.4.0` ile güncellendi; `.venv` kurulumu ve `pip check` (`No broken requirements found`) doğrulandı.
  5. `.github/workflows/tests.yml` `integration/merge-a-b` dalını kapsayacak ve `pip check` + tüm 53 testi çalıştıracak biçimde güncellendi.
  6. Mevcut 45 birleşik test (**45 passed**) doğrulandı; ardından gerçek `SiteApiClient` ↔ canlı `Uvicorn` için kalıcı `tests/test_e2e_client.py` (8 test, **8 passed**) eklendi.
  7. 41 Python dosyasının sözdizimi, Flet `1.1.4` + 10 ekran import smoke testi, izole CLI seed/yedek/salt-okunur `integrity_check`/geri yükleme, `git diff --check` ve 63 dosyalık gizli veri/çakışma taraması başarıyla tamamlandı.
  8. Fiziksel Android testinde tespit edilen gerçek arayüz yerleşim hataları giderildi (öncesinde `runtime\backups\ui_fix_20261215_175424` yedeği alındı):
     - `mobile/site_ui/screens/odemeler.py`: `ft.Row(wrap=True)` içindeki `expand=True` çakışması kaldırılarak büyük gri alan hatası ve erişilemeyen `Onayla`/`Reddet` butonları düzeltildi; `Dekontu Önizle` için 240 px sınırlı `ft.Image(src=raw, fit=ft.BoxFit.CONTAIN)` uygulama içi önizleme penceresi eklendi; Makbuz & QR modalı butonları `ft.Row` içine alınıp sabit `width=340` kaldırıldı.
     - `mobile/site_ui/screens/giris.py`: Sunucu ayarları penceresindeki `Bağlantıyı Test Et` butonu `ft.Row` içine alındı, `Çevrimdışı DEMO Modu` kaydırmalı/iki satırlı duyarlı satıra dönüştürüldü, sabit `width=330` kaldırıldı ve `scrollable=True` eklendi.
     - `components.py`, `aidatlar.py`, `daireler.py`, `duyurular.py`, `finans.py`, `talepler.py`: Tüm `AlertDialog`'lar `scrollable=True` + duyarlı genişliğe alındı ve `SnackBar` sabit `width=376` kaldırıldı.
- **Kalanlar:** Güncel commit'ten yeni Android APK derlenmesi ve fiziksel Android telefon kabul testlerinin tamamlanması.

---

## 2026-12-16 — Fiziksel Android Test Sonuçları, Kalıcı API Adresi & Grafik Düzeltmeleri (`integration/merge-a-b`)

- **Dal:** `integration/merge-a-b`
- **Gerçek Fiziksel Android Cihaz Test Sonuçları:**
  - Yeni APK kurulumu, canlı FastAPI sunucu bağlantısı, 3 rol girişi (`ADMIN`/`RESIDENT`/`AUDITOR`), 600 TL kısmi ödeme onayı (borç 1.500 TL → 900 TL, net kasa 6.950 TL → 7.550 TL), 500 TL ödeme reddi, dekont yükleme ve önizleme, PDF makbuz üretimi/indirme/paylaşma/açma, **Google Lens ile gerçek QR kod okutma ve merkezi sunucudan doğrulama**, uygulama içi geçerli/geçersiz makbuz doğrulaması, 4 daireye Ocak 2027 için 6.000 TL toplu aidat (sakinde 3.900 TL kalan borç), asansör arıza talebi + yönetici notu/çözüm, duyuru yayınlama/okuma, denetçi salt-okunur görünüm ve Wi-Fi kesintisi hata yönetimi başarıyla doğrulandı.
- **Tespit Edilen 2 Kusur ve Yapılan Düzeltmeler (Öncesinde `runtime/backups/fix_url_chart_20261216_121322/` SHA-256 doğrulamalı yedeği alındı):**
  1. *API Sunucu Adresi Kalıcılığı (`mobile/site_ui/utils.py`, `app.py`, `screens/giris.py`):* Yalnızca `{"api_base_url": "..."}` saklayan tek kaynaklı atomik `client_settings.json` (`FLET_APP_STORAGE_DATA`) eklendi; boş/geçersiz URL reddi, depolama hatasında çökmeden kullanıcı uyarısı, çıkışta URL koruması ve `Bağlantıyı Test Et` işleminin kayıtlı adresi değiştirmemesi sağlandı. JWT/parola/kullanıcı bilgisi diske yazılmaz; sabit IP eklenmedi.
  2. *Ana Panel Grafik Tutar Kesilmesi (`mobile/site_ui/components.py`):* `hero_chart_card` içinde 1–2 aylık kartlar küçük ekranlar (320–360 dp) için alt alta `ft.Column` yerleşimine alındı, sabit `width=140` kaldırıldı ve alt özet satırlarına `wrap=True` eklendi; finansal hesaplamalar değiştirilmedi.
  3. *Otomatik Regresyon Testleri (`tests/test_mobile_client_settings.py`):* 7 yeni otomatik test eklendi; tam paket **60 passed, 0 failed, 0 skipped** (`120.27 s`), GitHub Actions CI Run `#49785456490` (`success`), `py_compile` (`42` dosya), 10 ekran import, `git diff --check` ve 64 dosyalık gizli veri/sabit IP taraması temiz geçti (`37b03c0`).
- **Nihai APK Fiziksel Doğrulama (Redmi 10A, Android 11 — 2026-12-16):**
  - `MobilSiteYonetim-v1.0.0-final-37b03c0.apk` (`146.485.422 bayt`, SHA-256: `4574E6D65371D2AA9E1476DDE811C6343FF24482E3E7A8292B9B8A610540C165`, Microsoft Defender temiz) kuruldu ve açıldı.
  - **FIX-01 BAŞARILI:** API adresi uygulama kapatılıp yeniden açıldığında ve yönetici hesabından çıkış yapıldığında korundu; bağlantı testi başarılı oldu.
  - **FIX-02 BAŞARILI:** Yönetici ana panelinde Kasım ve Aralık finansal grafikleri alt alta görüntülendi; gelir, gider ve net tutar etiketleri kesilmeden okundu (Net kasa: `7.550 TL`, Kalan borç: `17.400 TL`, Toplam gider: `3.050 TL`, Tahsilat oranı: `%3,33`, Bekleyen onay: `0`; önceki duyuru ve kayıtlar korundu).
- **Sonraki Adım:** Ekip onayıyla `integration/merge-a-b` → `dev` → `main` nihai teslim aktarımı.

---

## 2026-12-17 — Geliştirici B (Solin — `solinss`, `feat/admin-analytics`)

- **Dal:** `feat/admin-analytics` (`main` @ `5332356` tabanından ayrı izole çalışma klasörü `C:\Users\Solin\Desktop\MobilSiteYonetimAnaliz` üzerinde oluşturuldu; `MobilSiteYonetimFinal` ve eski APK'lar korundu)
- **Amaç:** Öğretmen geri bildirimi doğrultusunda yalnızca yönetici ödeme ekranına blok bazlı aidat grafikleri, ödeme durumu analizi ve kişi/daire bazlı ayrıntılı borç takibi eklemek; mevcut şema, API sözleşmeleri, sakin/denetçi ekranları ve 60 otomatik testi korumak.
- **Yapılan İşler:**
  1. **Salt Okunur İnceleme ve Kapsam Kararı:** Veritabanı şeması (`src/db.py`) incelendi; `financial_transactions` tablosunda `block_id` bulunmadığı raporlandı. Kullanıcı onayıyla Seçenek A seçilerek şema değiştirilmedi ve ortak giderler bloklara dağıtılmadı (`block_expense_supported=False`).
  2. **Backend (`src/api_analiz.py`, `src/api.py`):** Yalnızca `ADMIN` rolüne açık `GET /api/v1/admin/analytics/dues` uç noktası eklendi. Ödemeler (`payments`) ve aktif sakinler (`apartment_residents`) ayrı alt sorgularla birleştirilerek çoklu sakin/ödemede çift sayım önlendi; vadesi geçmiş (`is_overdue`) ile ödeme seviyesi (`payment_tier`: `FULL`/`PARTIAL`/`NONE`) bağımsız hesaplandı; Türkçe arama, blok/dönem/durum filtreleri ve `limit`/`offset` sayfalama eklendi.
  3. **Mobil Arayüz (`mobile/site_ui/api_client.py`, `mobile/site_ui/screens/odemeler.py`):** `SiteApiClient.get_admin_dues_analytics(...)` (ağ hatasında DEMO'ya düşmeden `ApiError` döner) ve yalnızca `ADMIN` rolü için 2 sekmeli yapı (`İşlemler & Makbuz` varsayılan açık, `Blok Analizi & Borç` ikinci sekme) eklendi. Analiz API hatası mevcut ödeme ekranından yalıtıldı; onay ve manuel tahsilat sonrası analiz otomatik yenilenir; blok grafiğine dokunulduğunda yalnızca borç listesi filtrelenir ve diğer blok grafikleri korunur.
  4. **Test ve Görsel QA (`tests/test_admin_analytics.py`):** 7 yeni otomatik test eklendi; tam regresyon paketi **67 passed, 0 failed, 0 skipped** (`51.64 s`) sonucuyla geçti. Tarayıcı QA'da `360×800` genişlikte yakalanan `"Site Geneli Aidat Özeti"` tutar kırpılması 2+1 geniş satır düzeniyle giderilip `360/390/430 px` ile sakin/denetçi izolasyonu doğrulandı.
  5. **Yeni Android APK Derlemesi ve Doğrulama:** Mevcut Flutter `3.47.9`, Android SDK (`build-tools 36.0.0`), JDK `17.0.13+11` ve `flet_cli 1.1.4` ile temiz ASCII dizininde (`C:\Users\Solin\mobil_site_apk_admin_analytics`) `MobilSiteYonetim-v1.0.0-admin-analytics.apk` (`146.506.134 bayt`, SHA-256: `F6E7BC953A46084ED0BB318E7C44E41196BE3B3177F8AB86035B8452BC6D91D2`) üretildi; `apksigner` (`Verifies`, v2) ve `aapt2` (`minSdkVersion: 24`, `targetSdkVersion: 36`) doğrulamaları tamamlandı ve masaüstüne kopyalandı.
- **Sonraki Adım:** Büşra ile yeni APK üzerinde fiziksel Android cihaz doğrulaması ve ardından kontrollü GitHub birleştirmesi.

---

## 2026-12-17 — Geliştirici A (Büşra — `BSakarya001`) Bağımsız Kabul, Regresyon ve Redmi 10A Doğrulaması (`feat/admin-analytics`)

- **Dal / Ortam:** `feat/admin-analytics` (`ed05d2d4e223b43047bbd300ffb54cb05f05122e`) — orijinal `MobilSiteYonetimProjesi` deposuna, orijinal `android_demo.db` veritabanına (SHA-256 `66CCC8CF...`, değişmedi) ve önceki çalışan `MobilSiteYonetim-v1.0.0-final-37b03c0.apk` dosyasına dokunulmadan ayrı izole klasörde (`C:\Users\Lenovo\Desktop\MobilSiteYonetimKabul_ed05d2d`) yürütüldü.
- **Gerçekleştirilen Bağımsız Doğrulamalar (Aşama 1–7):**
  1. **Salt Okunur Kod & Güvenlik İncelemesi:** PR #4 (`feat/admin-analytics` → `dev`, `mergeable_state: clean`, `8` dosya) incelendi; veritabanı şema değişikliği (`0`), yeni bağımlılık (`0`), f-string SQL (`0`), `float()` (`0`) ve sabit IP (`0`) olmadığı, `require_roles("ADMIN")` korumasının zorunlu olduğu doğrulandı.
  2. **İzole Veritabanı Kopyası ve Otomatik Regresyon:** SQLite Online Backup API ile kopyalanan `android_demo_kabul.db` (`PRAGMA integrity_check: ok`, 12 tablo birebir eşit) ve `private_files` (`4` dosya) doğrulandı; izole `python -m pytest -q` sonucu **67 passed, 0 failed, 0 skipped** (`124.17 s`), GitHub Actions CI Run `#50117392121` **`success`** olarak teyit edildi.
  3. **Canlı İzole Sunucu, RBAC ve APK Bütünlüğü:** `0.0.0.0:8000` üzerinde izole sunucu başlatılarak `GET /api/v1/admin/analytics/dues` RBAC (`401`/`403`/`200`), `search` sınırları (`120`→`200`, `121`→`422`), `110` karakter Türkçe uzun sakin adı ve canlı PDF/QR doğrulama uç noktaları (`HTTP 200`, `%PDF-`, `VALID`) doğrulandı. Masaüstündeki `MobilSiteYonetim-v1.0.0-admin-analytics.apk` için boyut (`146.506.134 bayt`), SHA-256 (`F6E7BC95...`), Windows Defender temizliği ve önceki `37b03c0` APK ile birebir v2 sertifika parmak izi (`9ff4c8eb...`) doğrulandı.
  4. **Fiziksel Redmi 10A Kabul Testleri ve Finansal Çapraz Uyum:** Kurulum, 3 rol girişi, `Blok Analizi & Borç`, blok/dönem/durum/Türkçe arama filtreleri, 600 TL ödeme onayı + 300 TL manuel tahsilat, rol izolasyonu ve bağlantı kesintisi doğrulandı. Test sonrası API ↔ izole SQLite finansal uyumu kuruşu kuruşuna eşleşti (`18.000 TL` tahakkuk, `2.100 TL` tahsilat, `15.900 TL` kalan borç, `%11,67` tahsilat, `12.100 TL` gelir, `3.050 TL` gider, `9.050 TL` net kasa).
  5. **Kayıt Altına Alınan Sınırlar ve Tekrarlanmayan Testler:** Yeni APK'da fiziksel QR okutma, Android PDF paylaşımı, yeni ödeme reddi/dekont/talep/duyuru akışları tekrar edilmedi (önceki `37b03c0` APK ve 67 otomatik testte doğrulanmıştır); APK derleme-içi commit SHA damgası yokluğu ve Büşra makinesinde `apksigner` bulunmaması sınırlamaları belgelendi.
  6. **Dokümantasyon Güncellemesi:** İzole `feat/admin-analytics` dalında `README.md`, `docs/TEST_RAPORU.md` ve `docs/GELISTIRME_GUNLUGU.md` güncellendi.
- **Sonraki Adım:** Ekip onayıyla dokümantasyon commit/push ve ardından PR #4 (`feat/admin-analytics` → `dev`) ve `dev` → `main` birleştirmesi (henüz birleştirilmedi).
