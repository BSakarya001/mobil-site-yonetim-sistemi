# Birleşik Otomatik Test ve Doğrulama Raporu

Bu rapor, Geliştirici A (`feat/devA-backend`) ve Geliştirici B (`feat/devB-mobile`) dallarının bireysel tarihsel test sonuçlarını ile `integration/merge-a-b` dalında gerçekleştirilen bağımsız birleşik entegrasyon doğrulamalarını birbirinden ayrı olarak belgelemektedir.

> **Açık Beyan:** Fiziksel Android cihaz ve telefon kamerasıyla gerçek QR okutma testleri (`AND-01..AND-09`) henüz yapılmamıştır ve aşağıda **BEKLİYOR** olarak işaretlenmiştir.

---

## 1. Birleşik Entegrasyon Doğrulaması (`integration/merge-a-b` — 2026-12-15)

**Çalışma Ortamı:** Windows, Python `3.12.10`, Pytest `9.2.0`, FastAPI `0.168.0`, Flet `1.1.4`, HTTPX `0.29.0`, Pandas `3.1.2`, Matplotlib `3.11.2`  
**`pip check` Sonucu:** `No broken requirements found.`

| Doğrulama Paketi | Komut / Yöntem | Gerçek Sonuç | Durum |
|---|---|---|---|
| Mevcut Birleşik Paket (24 A + 21 B) | `.\.venv\Scripts\python.exe -m pytest -v` | **45 passed, 0 failed, 0 skipped** (`53.40 s`) | **BAŞARILI** |
| Yeni Kalıcı E2E Paketi (`tests/test_e2e_client.py` — gerçek `SiteApiClient` ↔ canlı `Uvicorn`) | `.\.venv\Scripts\python.exe -m pytest -v tests/test_e2e_client.py` | **8 passed, 0 failed, 0 skipped** (`84.25 s`) | **BAŞARILI** |
| Toplam Birleşik Otomatik Paket (24 A + 21 B + 8 E2E) | `.\.venv\Scripts\python.exe -m pytest -q` | **53 passed, 0 failed, 0 skipped** *(1 Starlette/httpx deprecation uyarısı)* | **BAŞARILI** |
| Flet 1.1.4 + 10 Mobil Ekran Import ve Sözdizimi Kontrolü | `py_compile` (41 dosya) + `flet` ve 10 ekran import + `AlertDialog` duyarlılık denetimi | **41/41 dosya derlendi, 10/10 ekran hatasız, tüm AlertDialog'lar `scrollable=True` ve sabit genişliksiz** | **BAŞARILI** |
| İzole CLI Seed (2x), Online Yedekleme, Salt-Okunur `integrity_check` ve Geri Yükleme | `python -m src.db --init-demo` (×2), `--backup`, `mode=ro`, `--restore` | İlk seed oluşturdu, 2. seed tüm sayaçlar `0`, `integrity_check=ok` | **BAŞARILI** |
| Güvenlik, Çakışma İşareti ve `git diff --check` Taraması | 63 dosya otomatik tarama | **0 çakışma işareti, 0 gizli anahtar kalıbı, `git diff --check` temiz** | **BAŞARILI** |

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

## 4. Fiziksel Android Telefon Manuel Kabul Listesi (Bölüm 13.1 — BEKLİYOR)

| ID | Fiziksel Android Kabul Testi | Durum |
|---|---|---|
| AND-01 | APK dosyasının fiziksel Android telefona kurulup açılması | **BEKLİYOR** |
| AND-02 | Aynı Wi-Fi ağında APK içinden canlı merkezi API'ye (`http://<PC_IP>:8000/api/v1`) bağlanma | **BEKLİYOR** |
| AND-03 | Üç rol (`ADMIN`, `RESIDENT`, `AUDITOR`) ile fiziksel cihazda giriş/çıkış ve oturum sıfırlanması | **BEKLİYOR** |
| AND-04 | Yönetici oturumundan oluşturulan 1.500 TL aidatın diğer cihaz/sakin oturumunda yenilemeyle görünmesi | **BEKLİYOR** |
| AND-05 | Sakin cihazında gerçek galeriden JPEG/PNG dekont seçme/yükleme ve büyük/uygunsuz dosya reddi | **BEKLİYOR** |
| AND-06 | Onay sonrası oluşan QR kodlu PDF tahsilat makbuzunun Android cihazda indirilip açılması/paylaşılması | **BEKLİYOR** |
| AND-07 | **Zorunlu P0 QR Testi:** PDF üzerindeki gerçek QR kodun başka ekran/çıktıdan Android yerleşik kamerasıyla okutularak tarayıcıda geçerli seri no görülmesi + uygulama içi kodla sorgulama | **BEKLİYOR** |
| AND-08 | Yumuşak klavye açılması, uzun liste kaydırma, Android geri tuşu ve `docs/ekranlar/` ekran görüntüleri | **BEKLİYOR** |
| AND-09 | Wi-Fi/ağ kesintisinde hata mesajı (`Doğrulanamadı — tekrar deneyin`) ve ağ geri gelince güncel veri | **BEKLİYOR** |
