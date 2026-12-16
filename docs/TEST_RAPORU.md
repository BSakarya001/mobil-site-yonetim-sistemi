# Birleşik Otomatik Test ve Doğrulama Raporu

Bu rapor, Geliştirici A (`feat/devA-backend`) ve Geliştirici B (`feat/devB-mobile`) dallarının bireysel tarihsel test sonuçlarını ile `integration/merge-a-b` dalında gerçekleştirilen bağımsız birleşik entegrasyon doğrulamalarını birbirinden ayrı olarak belgelemektedir.

> **Açık Beyan:** Fiziksel Android cihaz üzerinde temel işlevlerin tamamı (APK kurulumu, gerçek FastAPI bağlantısı, 3 rol girişi, 600 TL onay / 500 TL ret, dekont yükleme/önizleme, PDF makbuz, Google Lens ile gerçek QR doğrulama, toplu aidat, arıza talebi, duyuru, denetçi salt-okunur ve Wi-Fi kesintisi) başarıyla doğrulanmıştır. Test sırasında tespit edilen **API adresinin kalıcı saklanmaması** ve **ana panel grafik tutar yazılarının kesilmesi** kusurları kaynak kodda giderilip `60/60` otomatik testle doğrulanmıştır; ancak bu iki düzeltmenin **yeni APK üzerinde fiziksel cihazla yeniden doğrulanması henüz yapılmamıştır (BEKLİYOR)**.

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

## 3. Raporlanan Android APK Bilgileri (Geliştirici B — İkili Dosya Bağımsız İncelenmedi)

| Alan | Raporlanan Değer | Doğrulama Durumu |
|---|---|---|
| **Dosya Adı** | `MobilSiteYonetim-v1.0.0.apk` *(Git dışında)* | Rapordan alındı |
| **Boyut** | `139,69 MB` (`146.480.022 bayt`) | Rapordan alındı |
| **Sürüm** | `1.0.0` (`versionCode: 1`) | `mobile/pyproject.toml` ile uyumlu |
| **Paket Kimliği** | `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi` | `mobile/pyproject.toml` ile uyumlu |
| **Derleme Tarihi** | `2026-12-15 02:04:07` | Rapordan alındı |
| **Raporlanan SHA-256** | `2F9D1FA34AFA7D804C5970D33618CED4B7132A261F8D12D40659FD4ABAC66037` | İkili dosya incelenmedi |
| **Hedef / Derleme SDK** | `compileSdkVersion=36`, `targetSdkVersion=36` (Android 16) | Rapordan alındı |
| **İzinler** | Yalnızca `android.permission.INTERNET` | `mobile/pyproject.toml` ile doğrulandı |
| **Derlendiği Commit SHA / İmza Türü** | Belgelenmemiş | **DOĞRULANAMADI** |

---

## 4. Fiziksel Android Telefon Manuel Kabul Testleri (2026-12-15 / 2026-12-16)

İzole demo veritabanı (`runtime/android_test_20261215_172421/android_demo.db`) ve canlı yerel Wi-Fi FastAPI sunucusu üzerinden gerçek Android cihazda yapılan test sonuçları aşağıdadır:

| ID | Fiziksel Android Kabul Testi | Gerçek Gözlem / Sonuç | Durum |
|---|---|---|---|
| AND-01 | APK dosyasının fiziksel Android telefona kurulup açılması | Yeni APK telefona başarıyla kuruldu ve açıldı | **BAŞARILI** |
| AND-02 | Aynı Wi-Fi ağında gerçek FastAPI sunucusuna bağlantı | Canlı FastAPI sunucusuna başarıyla bağlanıldı *(Not: ilk turda adres yeniden açılışta sıfırlandı; kaynak kodda düzeltildi, yeni APK ile tekrar doğrulama bekliyor)* | **KISMEN (Yeni APK ile kalıcılık tekrar testi BEKLİYOR)** |
| AND-03 | Üç rol (`ADMIN`, `RESIDENT`, `AUDITOR`) girişleri ve denetçi salt-okunur izolasyonu | Yönetici, site sakini ve denetçi girişleri çalıştı; denetçi finansal kayıtları gördü, kayıt ekleme butonu görünmedi | **BAŞARILI** |
| AND-04 | Toplu aidat tahakkuku ve borç yansıması | 4 daireye Ocak 2027 için toplam **6.000 TL** (daire başı 1.500 TL) aidat oluşturuldu; site sakini hesabında **3.900 TL** kalan borç doğrulandı | **BAŞARILI** |
| AND-05 | Kısmi ödeme, dekont yükleme/önizleme, onay/red ve kasa güncellemesi | Dekont yükleme ve önizleme çalıştı; **600 TL** ödeme onayı sonrası ilgili borç **1.500 TL → 900 TL** oldu, net kasa **6.950 TL → 7.550 TL** yükseldi; **500 TL** ödeme reddi bakiyeyi değiştirmedi | **BAŞARILI** |
| AND-06 | QR kodlu PDF tahsilat makbuzu üretimi, indirme, paylaşma ve açma | PDF makbuz oluşturuldu, indirildi, paylaşıldı ve Android cihazda açıldı | **BAŞARILI** |
| AND-07 | **Zorunlu P0 QR Testi:** Gerçek kamera/Google Lens ile QR okutma + uygulama içi doğrulama | **Google Lens** ile PDF üzerindeki gerçek QR kod okutularak merkezi sunucudan doğrulandı; uygulama içinde geçerli ve geçersiz makbuz doğrulaması doğrulandı | **BAŞARILI** |
| AND-08 | Arıza talebi, duyuru ve mobil arayüz uyumluluğu | Asansör arızası talebi oluşturuldu, yönetici notu ve çözüm durumu sakine yansıdı; duyuru yayınlandı ve diğer rollerde görüntülendi *(Not: dar ekranda ana panel grafik tutar yazıları kesildi; kaynak kodda düzeltildi, yeni APK ile tekrar doğrulama bekliyor)* | **KISMEN (Yeni APK ile grafik tekrar testi BEKLİYOR)** |
| AND-09 | Wi-Fi kesintisi hata yönetimi ve yeniden bağlanma | Wi-Fi kesildiğinde hata mesajı gösterildi; bağlantı geri geldiğinde veriler yeniden yüklendi | **BAŞARILI** |

### 4.1. Yeni APK ile Fiziksel Cihazda Yeniden Doğrulanacak 2 Düzeltme (**BEKLİYOR**)

| ID | Düzeltilen Kusur | Kaynak Kod & Otomatik Test Durumu | Yeni APK Fiziksel Cihaz Durumu |
|---|---|---|---|
| FIX-01 | API sunucu adresinin uygulama yeniden açılışında veya çıkışta sıfırlanması | `mobile/site_ui/{utils,app,screens/giris}.py` düzeltildi; `tests/test_mobile_client_settings.py` (6/6 PASSED) | **BEKLİYOR (Yeni APK gerekli)** |
| FIX-02 | Dar ekranda ana panel grafik tutar etiketlerinin kesilmesi | `mobile/site_ui/components.py` (`hero_chart_card` dikey ay kartları) düzeltildi; `tests/test_mobile_client_settings.py` (1/1 PASSED) | **BEKLİYOR (Yeni APK gerekli)** |
