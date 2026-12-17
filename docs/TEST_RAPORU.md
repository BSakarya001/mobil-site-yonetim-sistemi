# Birleşik Otomatik Test ve Doğrulama Raporu

Bu rapor, Geliştirici A (`feat/devA-backend`) ve Geliştirici B (`feat/devB-mobile`) dallarının bireysel tarihsel test sonuçlarını ile `integration/merge-a-b` dalında gerçekleştirilen bağımsız birleşik entegrasyon doğrulamalarını birbirinden ayrı olarak belgelemektedir.

> **Açık Beyan:** Fiziksel Android cihaz (**Redmi 10A, Android 11**) üzerinde hem temel işlevlerin tamamı hem de nihai APK (`MobilSiteYonetim-v1.0.0-final-37b03c0.apk`, commit `37b03c0`) ile `FIX-01` (kalıcı API sunucu adresi) ve `FIX-02` (küçük ekran ana panel grafik tutar etiketleri) düzeltmeleri başarıyla doğrulanmıştır. Önceki APK turunda doğrulanan senaryolar (ödeme onay/red, dekont, PDF, Google Lens QR, toplu aidat, arıza talebi, duyuru, denetçi salt-okunur, Wi-Fi kesintisi) ile nihai APK üzerinde yeniden doğrulanan senaryolar aşağıda açıkça ayrılmıştır.

---

## 1. Birleşik Entegrasyon Doğrulaması (`integration/merge-a-b` — 2026-12-15 / 2026-12-16)

**Çalışma Ortamı:** Windows, Python `3.12.10`, Pytest `9.2.0`, FastAPI `0.168.0`, Flet `1.1.4`, HTTPX `0.29.0`, Pandas `3.1.2`, Matplotlib `3.11.2`  
**`pip check` Sonucu:** `No broken requirements found.`

| Doğrulama Paketi | Komut / Yöntem | Gerçek Sonuç | Durum |
|---|---|---|---|
| Önceki Birleşik Paket (24 A + 21 B) | `.\.venv\Scripts\python.exe -m pytest -v` | **45 passed, 0 failed, 0 skipped** (`53.40 s`) | **BAŞARILI** |
| Kalıcı E2E Paketi (`tests/test_e2e_client.py` — gerçek `SiteApiClient` ↔ canlı `Uvicorn`) | `.\.venv\Scripts\python.exe -m pytest -v tests/test_e2e_client.py` | **8 passed, 0 failed, 0 skipped** (`84.25 s`) | **BAŞARILI** |
| Kalıcı API URL & Ana Panel Grafik Testleri (`tests/test_mobile_client_settings.py`) | `.\.venv\Scripts\python.exe -m pytest -v` içinde | **7 passed, 0 failed, 0 skipped** | **BAŞARILI** |
| **Güncel Toplam Birleşik Otomatik Paket (24 A + 21 B + 8 E2E + 7 Mobil Ayar/Grafik)** | `.\.venv\Scripts\python.exe -m pytest -v` (`2026-12-16`) | **60 passed, 0 failed, 0 skipped** (`120.27 s`, 1 adet `StarletteDeprecationWarning`) | **BAŞARILI** |
| Flet 1.1.4 + 10 Mobil Ekran Import ve Sözdizimi Kontrolü | `py_compile` (42 dosya) + `flet` ve 10 ekran import + `AlertDialog` duyarlılık denetimi | **42/42 dosya derlendi, 10/10 ekran hatasız, tüm AlertDialog'lar `scrollable=True` ve sabit genişliksiz** | **BAŞARILI** |
| İzole CLI Seed (2x), Online Yedekleme, Salt-Okunur `integrity_check` ve Geri Yükleme | `python -m src.db --init-demo` (×2), `--backup`, `mode=ro`, `--restore` | İlk seed oluşturdu, 2. seed tüm sayaçlar `0`, `integrity_check=ok` | **BAŞARILI** |
| Güvenlik, Çakışma İşareti, Sabit IP ve `git diff --check` Taraması | 64 dosya otomatik tarama (`2026-12-16`) | **0 çakışma işareti, 0 gizli anahtar kalıbı, 0 sabit LAN IP, `git diff --check` temiz** | **BAŞARILI** |

> **Yeni Kalıcı E2E Kapsamı (`tests/test_e2e_client.py`, 8 test):** Sağlık/Docs/OpenAPI (`tickets` & `announcements` dahil), 3 rol giriş + hatalı parola/geçersiz token, blok/daire/sakin/rol engelleri (`403`), 1.500 TL toplu aidat + çift dönem engeli + 500 TL kısmi ödeme + PNG dekont (`415`/`400` engelleri) + yönetici onayı + çift onay (`409`) + 1.000 TL manuel tam kapatma + `idempotency_key`, PDF indirme + yetkisiz `404` + JSON/HTML QR doğrulama/gizlilik + `regenerate`, gelir-gider/raporlar + denetçi salt-okunur (`403`), arıza talebi + denetçi talep `403` + duyurular, gerçek ağ kesintisi (`NETWORK_ERROR`).

---

## 2. Önceki Bireysel Dal Test Sonuçları (Tarihsel Kayıtlar)

### 2.1. Geliştirici A — Backend Paketi (`feat/devA-backend` @ `78b8e2f`, 2026-12-12)
- **Ortam:** Windows, Python `3.12.10`, Pytest `9.2.0`
- **Sonuç:** **24 passed, 0 failed, 0 skipped, 0 error** (`23.39 s`, 1 adet `StarletteDeprecationWarning`)
- **GitHub Actions CI:** Run `#48972683787` (`success`)
- **Kapsam:**
  - `tests/test_api.py` (4): Sağlık kontrolü, Swagger/OpenAPI, dekont dosya türü (`415`) / boyut (`413`) / yetki (`404`), yol geçişi engeli, gelir-gider filtreleri, sakin kişisel özeti.
  - `tests/test_auth.py` (9): 3 rol giriş/`/auth/me`, hatalı parola, pasif kullanıcı, token yok/bozuk/süresi dolmuş/`alg: none`/yanlış imza, giriş hız sınırı (`429`), rol yükseltme engeli (`422`), başka daire engeli (`404`), denetçi salt okunur (`403`), SQL Injection koruması.
  - `tests/test_finans.py` (7): `float` yasağı ve kuruş/TL yardımcıları, blok/daire/sakin/geçmiş yönetimi, toplu aidat/pasif daire/çift dönem/negatif tutar, kısmi/tam/fazla ödeme/ret/idempotency/kasa hesabı, eş zamanlı ödeme onayı (`ThreadPoolExecutor`), transaction rollback, idempotent demo seed + SQLite Online Backup/Restore.
  - `tests/test_makbuz_qr.py` (4): Türkçe PDF + benzersiz seri no + `VERIFY_BASE_URL` (localhost yok), açık JSON + Türkçe HTML QR doğrulama/gizlilik/`REVOKED`, PDF hatası sonrası `regenerate` (aynı seri ve QR, tek ödeme), yetkisiz PDF engeli ve doğrulama hız sınırı (`429`).
- **İzole Geçici Dizin CLI & Canlı Uvicorn Doğrulaması:** `--init-demo` (çift çalıştırma idempotency), `--backup`, `--restore`, `GET /api/v1/health` (`200`), `GET /docs` (`200`), `GET /openapi.json` (`200`, `25` yol).

### 2.2. Geliştirici B — Mobil, İletişim ve Veri Analizi Paketi (`feat/devB-mobile` @ `0f0fdb2`, 2026-12-15)
*(Tarihsel not: Geliştirici B raporunu `feat/devB-mobile` üzerinde yerel olarak hazırlayıp `521d62b` ve `0f0fdb2` commit'leriyle GitHub'a yüklemiş ve PR #1'i açmıştır.)*
- **Ortam:** Windows 11, Python `3.12.10`, Flet `1.1.4`, HTTPX `0.29.0`, Pandas `3.1.2`, Matplotlib `3.11.2`, Pytest `9.2.0`
- **Bildirilen Sonuçlar:**
  - Tekil Geliştirici B paketi (`test_veri.py`: 10, `test_model.py`: 7, `test_iletisim.py`: 4): **21 passed, 0 failed, 0 skipped** (`9.81 s`)
  - İzole birleşik paket (24 A + 21 B): **45 passed, 0 failed, 0 skipped** (`34.56 s`)
  - `notebooks/kesif.ipynb` (`nbclient` Run All): 24 ay (`2025-01`..`2026-12`), ilk 18 ay eğitim / son 6 ay test; `GiderTahminModeli(w=3)` Test MAE: **`2.233,33 TL`**, Naive Baseline MAE: **`1.391,67 TL`**, `2027-01` tahmini: **`63.766,67 TL`** (`6.376.667 kuruş`).
  - İzole canlı API E2E (`SiteApiClient` ile 14 senaryo `QA-01..QA-14`): **14/14 BAŞARILI**.
  - Tarayıcı mobil arayüz QA (`360×800`, `390×844`, `430×932`, `UI-01..UI-09`): **9/9 BAŞARILI**.

---

## 3. Nihai Android APK Doğrulama Bilgileri (2026-12-16)

| Alan | Gerçek Değer | Doğrulama Durumu |
|---|---|---|
| **Nihai Dosya Adı** | `MobilSiteYonetim-v1.0.0-final-37b03c0.apk` *(Git dışında)* | **DOĞRULANDI** |
| **Kaynak Dal / Commit SHA** | `integration/merge-a-b` @ `37b03c032957888e57c8eedec0d0c87b8b95e861` | **DOĞRULANDI** |
| **Dosya Boyutu** | `146.485.422 bayt` (`~139,70 MB`) | **DOĞRULANDI** |
| **SHA-256** | `4574E6D65371D2AA9E1476DDE811C6343FF24482E3E7A8292B9B8A610540C165` | **EŞLEŞTİ** (bilgisayarda doğrulandı) |
| **Güvenlik Taraması** | Microsoft Defender taraması: **Tehdit bulunmadı** | **DOĞRULANDI** |
| **Paket Kimliği / Sürüm** | `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi` / `1.0.0` (`versionCode: 1`) | `mobile/pyproject.toml` ile uyumlu |
| **İzinler** | Yalnızca `android.permission.INTERNET` | `mobile/pyproject.toml` ile doğrulandı |
| **Fiziksel Test Cihazı** | **Redmi 10A — Android 11** | Kurulum ve açılış **BAŞARILI** |

*(Tarihsel not: Önceki ara APK adayı `MobilSiteYonetim-v1.0.0.apk`, `146.480.022 bayt`, SHA-256 `2F9D1FA34AFA7D804C5970D33618CED4B7132A261F8D12D40659FD4ABAC66037` ilk fiziksel test turunda kullanılmıştır.)*

---

## 4. Fiziksel Android Telefon Manuel Kabul Testleri (2026-12-15 / 2026-12-16)

İzole demo veritabanı (`runtime/android_test_20261215_172421/android_demo.db`) ve canlı yerel Wi-Fi FastAPI sunucusu üzerinden gerçek Android cihazda (**Redmi 10A, Android 11**) yapılan test sonuçları aşağıdadır. İlk turda (ara APK) doğrulanan senaryolar ile nihai APK (`37b03c0`) üzerinde yeniden doğrulanan senaryolar ayrı sütunda belirtilmiştir:

| ID | Fiziksel Android Kabul Testi | Gerçek Gözlem / Sonuç | Test Edilen APK | Durum |
|---|---|---|---|---|
| AND-01 | APK dosyasının fiziksel Android telefona kurulup açılması | Redmi 10A (Android 11) üzerinde kurulum ve açılış sorunsuz | Nihai APK (`37b03c0`) | **BAŞARILI** |
| AND-02 | Aynı Wi-Fi ağında gerçek FastAPI bağlantısı ve kalıcı adres | Gerçek FastAPI bağlantısı, yönetici girişi, kapat-aç ve çıkış sonrası adres koruma + bağlantı testi başarılı | Nihai APK (`37b03c0`) | **BAŞARILI** |
| AND-03 | Üç rol (`ADMIN`, `RESIDENT`, `AUDITOR`) girişleri ve denetçi salt-okunur izolasyonu | 3 rol girişi çalıştı; denetçi finansal kayıtları gördü, kayıt ekleme butonu bulunmadı *(Yönetici girişi nihai APK'da tekrar doğrulandı)* | Ara APK (3 rol) + Nihai APK (`ADMIN`) | **BAŞARILI** |
| AND-04 | Toplu aidat tahakkuku ve borç yansıması | 4 daireye Ocak 2027 için toplam **6.000 TL** aidat oluşturuldu; site sakini hesabında **3.900 TL** kalan borç doğrulandı *(Nihai APK'da tekrar çalıştırılmadı; mevcut kayıtlar korundu)* | Ara APK | **BAŞARILI** |
| AND-05 | Kısmi ödeme, dekont yükleme/önizleme, onay/red ve kasa güncellemesi | Dekont yükleme ve önizleme çalıştı; **600 TL** onay sonrası borç **1.500 TL → 900 TL**, net kasa **6.950 TL → 7.550 TL**; **500 TL** ret bakiyeyi değiştirmedi *(Nihai APK'da mevcut 7.550 TL kasa doğrulandı)* | Ara APK + Nihai APK (bakiye) | **BAŞARILI** |
| AND-06 | QR kodlu PDF tahsilat makbuzu üretimi, indirme, paylaşma ve açma | PDF makbuz oluşturuldu, indirildi, paylaşıldı ve Android cihazda açıldı *(Nihai APK'da tekrar çalıştırılmadı)* | Ara APK | **BAŞARILI** |
| AND-07 | **Zorunlu P0 QR Testi:** Google Lens ile gerçek QR okutma + uygulama içi doğrulama | **Google Lens** ile PDF üzerindeki gerçek QR kod okutularak merkezi sunucudan doğrulandı; uygulama içinde geçerli ve geçersiz makbuz doğrulaması doğrulandı *(Nihai APK'da tekrar çalıştırılmadı)* | Ara APK | **BAŞARILI** |
| AND-08 | Arıza talebi, duyuru ve ana panel grafik uyumluluğu | Asansör arızası talebi, yönetici notu/çözüm ve duyurular çalıştı; nihai APK'da Kasım ve Aralık grafikleri alt alta, tüm tutar etiketleri kesilmeden okundu | Ara APK (talep/duyuru) + Nihai APK (grafik/duyurular) | **BAŞARILI** |
| AND-09 | Wi-Fi kesintisi hata yönetimi ve yeniden bağlanma | Wi-Fi kesildiğinde hata mesajı gösterildi; bağlantı geri gelince veriler yeniden yüklendi *(Nihai APK'da tekrar çalıştırılmadı)* | Ara APK | **BAŞARILI** |

### 4.1. Nihai APK (`37b03c0`) Üzerinde 2026-12-16 Fiziksel Doğrulama Özeti (Redmi 10A, Android 11)

| ID | Doğrulanan Düzeltme / Metrik | Gerçek Gözlem | Durum |
|---|---|---|---|
| FIX-01 | API sunucu adresi kalıcılığı (kapat-aç + çıkış + bağlantı testi) | Adres kaydedildi; uygulama tamamen kapatılıp yeniden açıldığında ve yönetici hesabından çıkış yapıldığında adres korundu; bağlantı testi başarılı | **BAŞARILI** |
| FIX-02 | Ana panel finansal grafik tutar etiketleri | Yönetici ana panelinde Kasım ve Aralık grafikleri alt alta görüntülendi; gelir, gider ve net tutar etiketleri kesilmeden okundu | **BAŞARILI** |
| MET-01 | Yönetici ana paneli canlı finans metrikleri | Net kasa: **7.550 TL**, Kalan toplam borç: **17.400 TL**, Toplam gider: **3.050 TL**, Tahsilat oranı: **%3,33**, Bekleyen ödeme onayı: **0**; önceki duyurular ve test kayıtları korundu | **BAŞARILI** |

---

## 5. Yönetici Blok Aidat Analizi ve Ayrıntılı Borç Takibi Doğrulaması (`feat/admin-analytics` — 2026-12-17)

`main` (`5332356`) tabanından oluşturulan izole çalışma klasörü (`C:\Users\Solin\Desktop\MobilSiteYonetimAnaliz`) ve `feat/admin-analytics` dalında, veritabanı şemasına ve mevcut 60 teste dokunulmadan geliştirilen yeni özelliklerin doğrulama sonuçlarıdır.

### 5.1. Otomatik Test Sonuçları (`pytest -q`)

| Test Paketi | Kapsam | Gerçek Sonuç | Durum |
|---|---|---|---|
| Mevcut Birleşik Regresyon Paketi (hiç değiştirilmedi) | 24 Backend A + 21 Mobil/Veri B + 8 E2E + 7 Ayar/Grafik | **60 passed, 0 failed, 0 skipped** | **BAŞARILI** |
| Yeni Yönetici Analiz Paketi (`tests/test_admin_analytics.py`) | Rol yetkisi (`401/403`), `/reports/summary` & `/dues` tutarlılığı, 3 blok karşılaştırması, bağımsız kısmi + vadesi geçmiş durumu, çoklu sakin/ödemede çift sayım yokluğu, Türkçe arama/sayfalama/boş dönem/geçersiz parametre, ağ hatasında DEMO'ya düşmeme ve ödeme ekranı hata/rol yalıtımı | **7 passed, 0 failed, 0 skipped** | **BAŞARILI** |
| **Güncel Toplam Otomatik Paket** | `.\.venv\Scripts\python.exe -m pytest -q` (`2026-12-17`) | **67 passed, 0 failed, 0 skipped** (`51.64 s`, 1 adet `StarletteDeprecationWarning`) | **BAŞARILI** |

### 5.2. Canlı Tarayıcı Mobil Arayüz QA Sonuçları (`127.0.0.1:8550` ↔ `127.0.0.1:8000`)

| Kontrol | Kapsam / Viewport | Gerçek Gözlem | Durum |
|---|---|---|---|
| Varsayılan Yönetici Sekmesi | `390×844` | `Ödemeler` ekranında `İşlemler & Makbuz` sekmesi varsayılan açık; bildirimler, manuel tahsilat ve onaylı makbuzlar korundu | **BAŞARILI** |
| Blok Grafiği & Etkileşimli Filtre | `390×844`, `430×932` | `A Blok` seçildiğinde ayrıntılı borç listesi 4 kayda filtrelendi; `A Blok` ve `B Blok` grafikleri görünür kaldı | **BAŞARILI** |
| Arama ve Bağımsız Durum Çipleri | `390×844` | Türkçe `Ayşe` araması (2 kayıt), `Sadece Vadesi Geçmiş` (4 kayıt) ve `Hiç Ödemeyen` filtreleri tutarlı çalıştı | **BAŞARILI** |
| Dar Ekran Düzeni (`360×800`) | `360×800` | İlk turda `"Site Geneli Aidat Özeti"` 3 sütunlu tutarlarda kırpılma (`...`) yakalandı; 2+1 geniş satır düzeniyle giderildi ve tekrar doğrulandı (`12.000,00 TL`, `500,00 TL`, `11.500,00 TL` kırpılmasız) | **BAŞARILI** |
| Sakin & Denetçi Rol İzolasyonu | `390×844` | Site sakini ve denetçi ekranlarında `Blok Analizi & Borç` sekmesinin görünmediği ve mevcut işlevlerin korunduğu doğrulandı | **BAŞARILI** |

### 5.3. Yeni Android APK Teknik Doğrulaması (`feat/admin-analytics` — 2026-12-17)

| Alan | Gerçek Değer | Doğrulama Durumu |
|---|---|---|
| **Dosya Adı / Konumu** | `MobilSiteYonetim-v1.0.0-admin-analytics.apk` *(Masaüstü, Git dışında; önceki 3 APK korundu)* | **DOĞRULANDI** |
| **Kaynak Dal** | `feat/admin-analytics` (`main` @ `5332356` tabanı; temiz ASCII staging: `C:\Users\Solin\mobil_site_apk_admin_analytics`) | **DOĞRULANDI** |
| **Derleme Tarihi** | `2026-12-17 20:22:55` (yerel saat) | **DOĞRULANDI** |
| **Dosya Boyutu** | `146.506.134 bayt` (`~139,72 MB`) | **DOĞRULANDI** |
| **SHA-256** | `F6E7BC953A46084ED0BB318E7C44E41196BE3B3177F8AB86035B8452BC6D91D2` | **DOĞRULANDI** |
| **İmza Doğrulaması (`apksigner 36.0.0`)** | `Verifies` — APK Signature Scheme v2 (`true`), 1 imzalayıcı (`CN=Android Debug`, RSA 2048-bit, Sertifika SHA-256: `9ff4c8ebdac5d8b308c5fa402746f1a2e31250cd69d67bb984ccb3bed062fac5`) | **BAŞARILI** |
| **Paket / Sürüm / SDK (`aapt2 36.0.0`)** | `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi` / `1.0.0` (`versionCode: 1`), `minSdkVersion: 24` (Android 7.0+), `targetSdkVersion: 36` | **DOĞRULANDI** |
| **İzinler (`aapt2 dump permissions`)** | `android.permission.INTERNET` (+ Android/Flutter `ACCESS_NETWORK_STATE`, `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`; kamera/konum/depolama izni yok) | **DOĞRULANDI** |
| **Fiziksel Android Cihaz Testi (Yeni Analiz Ekranı)** | Redmi 10A üzerinde Büşra ile kurulum ve yeni `Blok Analizi & Borç` canlı doğrulaması yapılacak | **BEKLİYOR** |
