# Geliştirme Günlüğü — Geliştirici B (Solin)

Bu günlük yalnızca gerçek geliştirme tarihlerinde gerçekleştirilen ve doğrulanan Geliştirici B çalışmalarını kaydeder. Yapay geçmiş oluşturulmamıştır. *(Ortak `dev` birleştirmesinde Geliştirici A'nın `2026-12-12` kaydı ile birleştirilecektir.)*

---

### 2026-12-13 — Geliştirici B (Solin)
- **Dal:** `feat/devB-mobile`
- **Amaç:** Geliştirici A'nın (`origin/feat/devA-backend`) API sözleşmesini ve entegrasyon rehberini salt okunur incelemek; Python `3.12.10` ortamını eşitlemek; veri analizi/model, iletişim API'si (`src/api_iletisim.py`), 10 ekranlı Flet Android mobil uygulaması ve ilk Android APK derlemesini tamamlamak.
- **Yapılan işler:**
  1. Ortak depo klonlandı ve çalışma dalı `feat/devB-mobile` olarak ayarlandı; Geliştirici A'nın `src/schemas.py`, `src/api.py`, `src/db.py`, `src/security.py`, `docs/API_SOZLESMESI.md` ve `docs/GELISTIRICI_B_ENTEGRASYON_REHBERI.md` dosyaları salt okunur incelendi.
  2. Büşra ile birebir sürüm uyumu için **Python `3.12.10`** kuruldu; proje içi `.venv` oluşturulup `flet==1.1.4`, `httpx==0.29.0`, `pandas==3.1.2`, `matplotlib==3.11.2`, `ipykernel==7.4.0`, `nbclient==0.11.0`, `nbformat==5.11.1`, `pytest==9.2.0` doğrulandı.
  3. Veri analizi ve model modülü geliştirildi: `data/ornek.csv` (24 ardışık ay yapay veri), `src/veri.py` (`veri_yukle`, `veri_dogrula`, `veri_temizle`, `veri_ozeti`), `src/model.py` (`GiderTahminModeli(window=3)`, `kronolojik_degerlendir`), `tests/test_veri.py`, `tests/test_model.py` ve `notebooks/kesif.ipynb` (baştan sona `nbclient` ile yürütüldü).
  4. İletişim API modülü geliştirildi: `src/api_iletisim.py` (`GET/POST /tickets`, `PATCH /tickets/{id}`, `GET/POST /announcements`) ve `tests/test_iletisim.py`.
  5. Flet 1.1.4 mobil uygulaması geliştirildi: `main.py`, `mobile/main.py`, `mobile/pyproject.toml`, `mobile/requirements.txt` (yalnız `flet==1.1.4`, `httpx==0.29.0`), `mobile/site_ui/` çekirdeği ve 10 rol bazlı ekran (`giris`, `ozet`, `daireler`, `aidatlar`, `odemeler`, `makbuz_dogrulama`, `finans`, `talepler`, `duyurular`, `profil`).
  6. Android SDK araç zinciri kontrol edildi (`Flutter 3.47.9`, `Temurin JDK 21.0.13`, Windows Geliştirici Modu açık); eksik `platforms;android-36`, `build-tools;35.0.0`, `build-tools;36.0.0` `sdkmanager` ile kuruldu.
  7. Gradle'ın Türkçe karakterli klasör yolu (`Mobil site yönetim sistemi`) hatasını git geçmişini ve kilitli klasörü bozmadan çözmek için temiz ASCII staging klasöründe (`C:\Users\Solin\mobil_site_apk_build`) `flet build apk` çalıştırıldı ve **138,06 MB** kurulabilir APK üretilip `aapt2` ile doğrulandı (`edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi`, API 36, `arm64-v8a`/`armeabi-v7a`/`x86_64`).
- **Değişen / eklenen dosyalar:** `main.py`, `data/ornek.csv`, `data/ciktilar/.gitkeep`, `docs/ekranlar/.gitkeep`, `src/veri.py`, `src/model.py`, `src/api_iletisim.py`, `tests/test_veri.py`, `tests/test_model.py`, `tests/test_iletisim.py`, `notebooks/kesif.ipynb`, `mobile/**`.
- **Neden bu çözüm seçildi?:** Mobil paket `mobile/` altında sunucu ve veri bilimi bağımlılıklarından tamamen yalıtıldı; `src/api_iletisim.py` Büşra'nın `src/api.py` otomatik router bağlantısına uyumlu yazıldı; ASCII staging dizini ile git deposu içine `build/` veya `.apk` kalıntısı girmeden temiz derleme alındı.
- **Karşılaşılan sorun ve çözümü:**
  - *Sorun:* Bilgisayarda Python `3.14.2` vardı; Büşra `3.12.10` kullanmıştı.  
    *Çözüm:* `winget` ile resmî Python `3.12.10` kuruldu.
  - *Sorun:* Flet `1.1.4` API değişiklikleri (`ElevatedButton` kaldırılmış, `TextField.helper_text` → `helper`, `page.window.width`).  
    *Çözüm:* Yüklü Flet `1.1.4` imzaları incelenip tüm kontroller güncel Flet 1.x API'sine uyarlandı.
  - *Sorun:* Gradle, üst klasördeki `ö` karakteri (`Mobil site yönetim sistemi`) nedeniyle hata verdi; klasör açık IDE yüzünden yeniden adlandırılamadı.  
    *Çözüm:* Yalnız `mobile/` kaynakları `C:\Users\Solin\mobil_site_apk_build` ASCII yoluna kopyalanarak derlendi; orijinal git deposu korunmuş oldu.
- **Çalıştırılan komutlar ve gerçek sonuçlar:**
  - `pytest -q tests/test_veri.py tests/test_model.py tests/test_iletisim.py` → `21 passed`
  - İzole A+B birleşik `pytest -v` → `45 passed`
  - Canlı HTTP E2E testi (`127.0.0.1:8019`) → Tüm 3 rol, 1.500→500 TL ödeme + PNG dekont + QR PDF (`79.187 B`) + talep/duyuru geçti.
  - `flet build apk --log-format plain --yes` → Çıkış kodu `0`, `138,06 MB` APK doğrulandı.
- **Commit/PR:** Henüz commit edilmedi (kullanıcı onayıyla GitHub Desktop üzerinden commit/push edilecek).
- **Sonraki güne kalan:** Arayüzün tarayıcı üzerinden detaylı görsel incelenmesi, tasarım iyileştirmeleri ve fiziksel Android cihaz kabul testleri.

---

### 2026-12-14 — Geliştirici B (Solin)
- **Dal:** `feat/devB-mobile`
- **Amaç:** Varsayılan Material görünümünden çıkarak 2026 mobil uygulama kalitesinde özgün bir UI/UX konsepti (kömür-siyah zemin, dumanlı gri cam kartlar, buz-turkuaz imza grafik/vurgu, yüzen koyu alt dock, mimari giriş görseli ve özgün logo) tasarlamak ve canlı önizlemede doğrulamak.
- **Yapılan işler:**
  1. Özgün mimari gece giriş görseli (`mobile/assets/login_hero.jpg`, `56,5 KB`) ve geometrik uygulama logosu (`mobile/assets/app_logo.jpg`, `3,9 KB`; `mobile/assets/icon.png`, `158,3 KB`) üretilip optimize edildi.
  2. `theme.py`, `components.py`, `navigation.py` ve `app.py` sıfırdan yenilendi: mat kömür-siyah zemin (`#1B1F22`), dumanlı gri kartlar (`#3B4248`), derin siyah yüzen alt dock (`#131618` + saf beyaz aktif sekme) ve `Playfair Display` + `Plus Jakarta Sans` tipografi eklendi.
  3. `screens/giris.py` ve `screens/ozet.py` baştan tasarlandı: kenardan kenara mimari giriş ekranı, Net Kasa Bakiyesi hero kartı içine entegre gerçek API verili buz-turkuaz sütun grafiği, eşit yükseklikli 2×2 bento KPI karoları, buz-turkuaz `Hızlı İşlemler` kartı ve avatarlı duyuru akışı oluşturuldu.
- **Değişen dosyalar:** `mobile/assets/login_hero.jpg`, `mobile/assets/app_logo.jpg`, `mobile/assets/icon.png`, `mobile/site_ui/theme.py`, `mobile/site_ui/components.py`, `mobile/site_ui/navigation.py`, `mobile/site_ui/app.py`, `mobile/site_ui/screens/giris.py`, `mobile/site_ui/screens/ozet.py`.
- **Çalıştırılan komutlar ve gerçek sonuçlar:**
  - Canlı backend (`127.0.0.1:8000`) ve Flet web önizleme (`127.0.0.1:8550`) ile 30 ekran oluşturma smoke-testi ve canlı görsel doğrulama başarılı; `login_hero.jpg` ve `app_logo.jpg` `200 OK`.
- **Eksik veya sonraki güne kalan:** Tüm ekranların 360/390/430 px kapsamlı tarayıcı QA testi, görsel kusurların giderilmesi ve `docs/TEST_RAPORU.md` / `README.md` güncellemeleri.

---

### 2026-12-15 — Geliştirici B (Solin)
- **Dal:** `feat/devB-mobile`
- **Amaç:** Şartname Bölüm 13 ve 13.1 kapsamındaki tüm otomatik, uçtan uca canlı API, Notebook ve 360/390/430 px tarayıcı testlerini yürütmek; Geliştirici B kaynaklı arayüz hatalarını düzeltip `TEST_RAPORU.md`, `GELISTIRME_GUNLUGU.md`, `README.md` ve `.gitignore` dosyalarını GitHub yüklemesine hazır hâle getirmek.
- **Yapılan işler:**
  1. İzole demo veritabanı üzerinde 14 senaryolu canlı API E2E testi (1.500 TL aidat → 500 TL kısmi ödeme + PNG dekont → onay → 1.000 TL kalan + 500 TL kasa + QR PDF + yetki/gizlilik/arıza/duyuru/ağ kesintisi) çalıştırıldı (**14/14 BAŞARILI**).
  2. Tarayıcıda **360×800**, **390×844** ve **430×932** genişliklerde tüm Geliştirici B ekranları 3 rol için denetlendi.
  3. Tespit edilen arayüz kusurları düzeltildi: tek aylık grafikte orantılı `Gelir` vs `Gider` çubukları, 2×2 bento eşit yükseklik (`118 px`), sakin hero kartı `Ödenen`/`Kalan` etiketleri, 2 satırlı kırpılmayan duyuru başlığı, sağ scrollbar bindirmesi, 360 px `12.000,00 TL` ve `127.0.0.1:8000` kırpılması, `Profil` kart genişliği ve `Oturumu Kapat` kontrastı, `Finans`/`Aidatlar`/`Ödemeler` filtre/dropdown metinleri ve `QR Doğrulama` dahili `(P0)` etiketi.
  4. Son arayüz tasarımı ve tüm QA düzeltmeleriyle mevcut önbellekteki Flutter `3.47.9`, Android SDK `36` + NDK `28.2.13676358`, Temurin JDK `21` ve Gradle `9.3.1` araçları kullanılarak temiz ASCII dizinde (`C:\Users\Solin\mobil_site_apk_build`) nihai Android APK yeniden derlendi ve `aapt2` ile doğrulandı:
     - **Dosya:** `MobilSiteYonetim-v1.0.0.apk` (`139,69 MB` / `146.480.022 bayt`, Git dışında)
     - **Paket / Sürüm:** `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi`, `v1.0.0` (`versionCode: 1`), `targetSdkVersion: 36`, `arm64-v8a`/`armeabi-v7a`/`x86_64`, özgün `icon.png` uygulama ikonu (`Generated app icons OK`)
     - **Derleme Tarihi:** `2026-12-15 02:04:07`
     - **SHA-256:** `2F9D1FA34AFA7D804C5970D33618CED4B7132A261F8D12D40659FD4ABAC66037`
  5. `.gitignore` (Geliştirici A'nın proje kurallarıyla birebir uyumlu), `docs/TEST_RAPORU.md`, `docs/GELISTIRME_GUNLUGU.md` ve `README.md` gerçek test ve APK derleme sonuçlarıyla güncellendi.
- **Değişen dosyalar:** `.gitignore`, `README.md`, `docs/TEST_RAPORU.md`, `docs/GELISTIRME_GUNLUGU.md`, `mobile/site_ui/components.py`, `mobile/site_ui/app.py`, `mobile/site_ui/screens/giris.py`, `mobile/site_ui/screens/ozet.py`, `mobile/site_ui/screens/profil.py`, `mobile/site_ui/screens/finans.py`, `mobile/site_ui/screens/aidatlar.py`, `mobile/site_ui/screens/odemeler.py`, `mobile/site_ui/screens/makbuz_dogrulama.py`.
- **Çalıştırılan komutlar ve gerçek sonuçlar:**
  - `pytest -q tests/test_veri.py tests/test_model.py tests/test_iletisim.py` → `21 passed`
  - İzole A+B birleşik `pytest -q` → `45 passed`
  - `notebooks/kesif.ipynb` (`Run All`) → `GiderTahminModeli(w=3) Test MAE: 2.233,33 TL`, `Naive MAE: 1.391,67 TL`, `2027-01 tahmini: 63.766,67 TL`
  - Canlı 14 senaryolu E2E → `14/14 PASSED`
  - Tarayıcı `360/390/430 px` doğrulama → Tüm kritik/düzeltilen kontroller geçti.
  - `flet build apk --log-format plain --yes` + `aapt2 dump badging` → Çıkış kodu `0`, `MobilSiteYonetim-v1.0.0.apk` (`139,69 MB`) doğrulandı.
- **Eksik veya sonraki aşamaya kalan:**
  - Fiziksel Android telefon manuel kabul testleri ve gerçek telefon kamerasıyla QR doğrulama testi (`AND-01..AND-09` — Büşra ile birlikte gerçekleştirilecek) ile `docs/ekranlar/` ekran görüntülerinin eklenmesi.
  - Kullanıcının VS Code terminalinden `feat/devB-mobile` dalında commit/push ve `dev` dalına Pull Request açması.
