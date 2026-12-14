# Kapsamlı Test ve Doğrulama Raporu — Geliştirici B

**Test Tarihi:** 2026-12-15  
**Test Sorumlusu:** Geliştirici B (Solin)  
**Dal / Taban Commit:** `feat/devB-mobile` (taban: `69f6c9f`, yerel çalışma alanı — henüz commit edilmedi)  
**Ortam:** Windows 11, Python `3.12.10`, Flet `1.1.4`, HTTPX `0.29.0`, Pandas `3.1.2`, Matplotlib `3.11.2`, Pytest `9.2.0`  
**Backend Referansı:** Geliştirici A (`origin/feat/devA-backend` @ `78b8e2f`) izole geçici dizinde gerçek FastAPI + SQLite sunucusu olarak çalıştırıldı; çalışma veritabanına ve backend dosyalarına müdahale edilmedi.

> **Birleştirme Notu:** Bu dosya `feat/devB-mobile` dalındaki Geliştirici B'nin gerçek test sonuçlarını kaydeder. `feat/devA-backend` ve `feat/devB-mobile` dalları `dev` üzerinde birleştirildiğinde Geliştirici A'nın 24 backend test bölümüyle birleşik nihai rapora dönüştürülecektir. Yapılmamış fiziksel Android cihaz testleri aşağıda açıkça **BEKLİYOR (Yapılmadı)** olarak işaretlenmiştir.

---

## 1. Otomatik Pytest Özeti

| Test Paketi | Komut | Gerçek Sonuç | Süre | Durum |
|---|---|---|---|---|
| Geliştirici B Tekil Paket (`test_veri`, `test_model`, `test_iletisim`) | `.\.venv\Scripts\python.exe -m pytest -q tests/test_veri.py tests/test_model.py tests/test_iletisim.py` | **21 passed, 0 failed, 0 skipped** (1 Starlette httpx deprecation uyarısı) | `9.81 s` | BAŞARILI |
| İzole Birleşik Paket (A: 24 + B: 21 = 45 test) | `.\.venv\Scripts\python.exe -m pytest -q` (izole entegrasyon dizini) | **45 passed, 0 failed, 0 skipped** | `34.56 s` | BAŞARILI |

### Geliştirici B Pytest Senaryo Kapsamı
- **`tests/test_veri.py` (10 test):** `data/ornek.csv` yükleme/temizleme (24 ardışık ay), kronolojik sıralama, türetilmiş toplam gider/net nakit/tahsilat oranı, eksik kolon reddi, tekrar dönem reddi, geçersiz `YYYY-MM` reddi, eksik değerin sessizce silinmemesi, negatif tutar reddi, olmayan/boş CSV hatası, sıfır payda (`NaN`) koruması.
- **`tests/test_model.py` (7 test):** `GiderTahminModeli(window=3)` son 3 ay hareketli ortalama hesabı, `fit()` öncesi `predict()` `RuntimeError`, yetersiz veri (< 3), negatif tutar, eksik/`NaN` değer, geçersiz `window`, veri sızıntısız kronolojik değerlendirme.
- **`tests/test_iletisim.py` (4 kapsamlı test):** Sakin talep oluşturma ve yalnızca kendi talebini görme, başka daireye talep açma engeli (`404`), yetkisiz roller (`403`), yönetici durum/not güncelleme ve geçersiz durum/filtre reddi (`422`/`400`), duyuru yayınlama (`ADMIN` `201`, diğer roller `403`) ve 3 rolün okuması (`200`), oturumsuz erişim (`401`).

---

## 2. Keşifsel Veri Analizi (EDA) ve Gider Tahmin Modeli (`notebooks/kesif.ipynb`)

`notebooks/kesif.ipynb` dosyası `nbclient` ile baştan sona (`Run All`) hatasız yürütüldü:

| Metrik | Gerçek Sonuç |
|---|---|
| Veri Kümesi | `data/ornek.csv` — 24 ardışık ay (`2025-01` .. `2026-12`), 0 eksik, 0 tekrar |
| Kronolojik Bölme | İlk 18 ay başlangıç eğitim, son 6 ay (`2026-07` .. `2026-12`) ileri yürüyen test (veri sızıntısı yok) |
| **`GiderTahminModeli (window=3)` Test MAE** | **`2.233,33 TL`** |
| **Naive Baseline (önceki ay) Test MAE** | **`1.391,67 TL`** |
| **Sonraki Dönem (`2027-01`) Gider Tahmini** | **`63.766,67 TL`** (`6.376.667 kuruş`) |
| Üretilen Grafikler | Tahsilat oranı çizgisi, aylık toplam gider çubuğu, kategori dağılımı, kronolojik model karşılaştırması (notebook içinde gömülü) |

---

## 3. Gerçek API Üzerinden Uçtan Uca (E2E) İş Kuralı ve Güvenlik Testleri

İzole geçici demo veritabanı (`qa_isolated.db`) ve canlı Uvicorn sunucusu (`http://127.0.0.1:8021`) üzerinde mobil istemcinin gerçek `SiteApiClient` sınıfı ile yürütülen **14 senaryo**:

| ID | Senaryo | Beklenen | Gerçek Sonuç | Durum | Kanıt |
|---|---|---|---|---|---|
| QA-01 | Sağlık kontrolü (`/api/v1/health`) | `200`, `status=ok` | `status=ok` | BAŞARILI | E2E `14/14` |
| QA-02 | Hatalı parola ile giriş | `401` ve Türkçe mesaj | `HTTP 401: E-posta veya parola hatalı.` | BAŞARILI | E2E `14/14` |
| QA-03 | 3 rol (`ADMIN`, `RESIDENT`, `AUDITOR`) giriş ve `/auth/me` | Doğru roller ve aktif daireler | `A=ADMIN, S1=RESIDENT, S2=RESIDENT, D=AUDITOR` | BAŞARILI | E2E `14/14` |
| QA-04 | Blok/daire/sakin oluşturma, bağlama ve geçmiş koruma | `RESIDENT` sabit rol + `end_date` kapanışı | `QA Blok`, Daire `99`, `end_date=2026-12-15` | BAŞARILI | E2E `14/14` |
| QA-05 | **1.500 TL** toplu aidat tahakkuku ve çift dönem engeli | 1. istekte oluşturma, 2. istekte `created=0` | `1. deneme created=5`; `2. deneme created=0, skipped=5` | BAŞARILI | E2E `14/14` |
| QA-06 | Daire bazlı borç gizliliği | Her sakin yalnızca kendi dairesini görür | Sakin 1 `apt=1` (`150.000 kr`), Sakin 2 `apt=2` | BAŞARILI | E2E `14/14` |
| QA-07 | Fazla ödeme (`400`), yanlış dosya türü (`415`), `>5 MB` (`413`) | İstemci çökmeden ret | `over=True, type415=True, size413=True` | BAŞARILI | E2E `14/14` |
| QA-08 | **500 TL** kısmi ödeme bildirimi + PNG dekont | `PENDING`, onay öncesi borç düşmez (`1.500 TL`) | `status=PENDING, has_att=True, kalan=150000 kr` | BAŞARILI | E2E `14/14` |
| QA-09 | Yönetici onayı → **1.000 TL kalan**, **+500 TL kasa**, çift onay engeli (`409`) | Kalan `100.000 kr`, kasa `+50.000 kr`, 2. onay `409` | `kalan=100000, kasa_fark=50000, makbuz=MKB-2026-000001, cift_onay_409=True` | BAŞARILI | E2E `14/14` |
| QA-10 | Gerekçeli ret + manuel tahsilat idempotency | Ret borcu değiştirmez; aynı `idempotency_key` çift ödeme üretmez | `ret_kalan=100000, manuel_kalan=75000, idem_ok=True` | BAŞARILI | E2E `14/14` |
| QA-11 | QR PDF indirme, başka daire engeli (`404`), JSON + HTML doğrulama, gizlilik, `regenerate` | `%PDF-`, Sakin 2 `404`, `VALID`/`INVALID`, HTML'de PII yok, aynı kod | `pdf=79130 B, S2_404=True, html_ok=True, regen_same=True` | BAŞARILI | E2E `14/14` |
| QA-12 | Bağlantı kesintisi yönetimi (QR doğrulama & API) | `NETWORK_ERROR` (`Doğrulanamadı — tekrar deneyin`), geçersiz belge sayılmaz | `qr_state=NETWORK_ERROR`, `health_net_err=True` | BAŞARILI | E2E `14/14` |
| QA-13 | Arıza/talep ve duyuru uçtan uca akış + yetki/gizlilik | Sakin 2 göremez, başka daire `404`, yönetici çözer, tüm roller duyuru okur, sakin duyuru `403` | Tüm alt kontroller `True` | BAŞARILI | E2E `14/14` |
| QA-14 | Denetçi salt okunur ve Sakin yönetici yetki engeli | Denetçi okuma `200`, tüm yazma/talep uçları `403`; Sakin `/blocks` `403` | `aud_reads=True, aud_403=[True,True,True,True], res_blocks_403=True` | BAŞARILI | E2E `14/14` |

---

## 4. Tarayıcı Mobil Arayüz ve Duyarlı Genişlik Testleri (`http://127.0.0.1:8550`)

Canlı backend (`http://127.0.0.1:8000/api/v1`, DEMO modu kapalı) ile tarayıcı üzerinden **360×800**, **390×844** ve **430×932** genişliklerde tüm Geliştirici B ekranları kontrol edildi:

| ID | Alan / Ekran | Beklenen | İlk Bulgu ve Yapılan B Düzeltmesi | Son Durum |
|---|---|---|---|---|
| UI-01 | `360×800` Giriş Ekranı | Taşma ve metin kesilmesi olmadan görünüm | İlk testte `127.0.0.1:80...` kırpıldı → alt araç kartı iç boşluğu dengelendi → **`127.0.0.1:8000` eksiksiz** | BAŞARILI |
| UI-02 | `360×800` Yönetici `Özet` | Taşmasız grafik, KPI ve dock | İlk testte `12.000,00 ...` kırpıldı → KPI değer puntosu `18` yapıldı → **`12.000,00 TL` eksiksiz**, orantılı `Gelir`/`Gider` çubukları | BAŞARILI |
| UI-03 | `390×844` ve `430×932` Giriş & `Özet` | 3 rolde kesilme/taşma olmadan kaydırma | 3 rol (`ADMIN`, `RESIDENT`, `AUDITOR`) üst ve alt bölümlerde sorunsuz | BAŞARILI |
| UI-04 | Yönetici & Denetçi `Finans` | Net kasa, filtre ve hareketler; Denetçide yazma butonu yok | İlk testte `Net Kasa Bakiye...` ve `Tür Filtresi` kırpıldı → `Net Kasa` / `Tümü` olarak düzeltildi; Denetçide yazma butonu yok | BAŞARILI |
| UI-05 | `Daireler`, `Yönetim Merkezi`, `Talepler`, `Duyurular` | Taşmasız tam işlevsellik | Tüm ekranlar `390×844` genişlikte hatasız ve taşmasız | BAŞARILI |
| UI-06 | `Aidatlar` | Toplu aidat, dönem filtresi ve borç kartları | İlk testte dönem filtresi ipucu 2 satıra taştı → tek satır (`Dönem (YYYY-MM)` / `Örn. 2026-12`) olarak düzeltildi | BAŞARILI |
| UI-07 | `Ödemeler` | Bildirimler, manuel tahsilat ve boş durum kartları | Boş durum kartları tam genişliğe alındı; borç açılır listesi `text_size=12` ile sadeleştirildi | BAŞARILI |
| UI-08 | `QR Doğrulama` | Geçersiz kodda `GEÇERSİZ BELGE`, dahili etiket yok | `gecersiz-kod-123` için kırmızı `GEÇERSİZ BELGE` doğrulandı; dahili `(P0)` etiketi kaldırıldı | BAŞARILI |
| UI-09 | `Profil & Ayarlar` (3 rol) | Tam genişlik kartlar ve yüksek kontrastlı çıkış | `Hızlı Araçlar` tam genişliğe alındı; `Oturumu Kapat` yüksek kontrastlı koyu kırmızı/beyaz (`#B83842`/`#FFFFFF`) yapıldı | BAŞARILI |

---

## 5. Backend (Geliştirici A — Büşra) Kaynaklı Tespit Edilen Sorunlar

- **Kritik / İşlevsel Hata:** **0 adet** (14/14 canlı E2E senaryosu ve 45/45 birleşik pytest testi hatasız geçti; güvenlik, yetki, gizlilik, kuruş hassasiyeti, atomik onay, çift işlem engeli, QR PDF ve HTML doğrulama tamamen sözleşmeye uygun).
- **Bilgilendirme / Düşük Öncelikli Not:** `pytest` çalıştırılırken FastAPI `TestClient` ile `httpx` kullanımı nedeniyle 1 adet `StarletteDeprecationWarning` görünüyor (işlevselliği etkilemiyor; Geliştirici A'nın önceki raporunda da kayıtlı).

---

## 6. Android APK Derleme ve `aapt2` Doğrulama Sonucu (**TAMAMLANDI**)

Son arayüz tasarımı (kömür-siyah / dumanlı gri / buz-turkuaz tema, `login_hero.jpg`, `app_logo.jpg`, özgün uygulama ikonu `icon.png` ve tüm QA düzeltmeleri) ile kurulu Flutter `3.47.9`, Temurin JDK `21.0.13`, Android SDK `36` + NDK `28.2.13676358` ve Gradle `9.3.1` önbellekleri kullanılarak temiz ASCII derleme dizininde (`C:\Users\Solin\mobil_site_apk_build`) nihai APK başarıyla üretildi:

| Alan | Gerçek Sonuç |
|---|---|
| **Derleme Durumu** | **TAMAMLANDI** (`flet build apk --log-format plain --yes` → çıkış kodu `0`) |
| **Dosya Adı** | `MobilSiteYonetim-v1.0.0.apk` *(derleme çıktısı: `mobil-site-yonetim-sistemi.apk`, Git dışında)* |
| **Boyut** | **`139,69 MB`** (`146.480.022 bayt`) |
| **Sürüm** | `1.0.0` (`versionCode: 1`) |
| **Paket Kimliği** | `edu.mbu1.siteyonetim.mobil_site_yonetim_sistemi` |
| **Derleme Tarihi** | `2026-12-15 02:04:07` |
| **SHA-256** | `2F9D1FA34AFA7D804C5970D33618CED4B7132A261F8D12D40659FD4ABAC66037` |
| **`aapt2` Doğrulaması** | `application-label='Site Yönetim'`, `compileSdkVersion='36'`, `targetSdkVersion='36'` (Android 16), `native-code: 'arm64-v8a' 'armeabi-v7a' 'x86_64'`; özgün `icon.png` ile `Generated app icons OK` |

---

## 7. Fiziksel Android Telefonda Yapılması Gereken Manuel Kabul Listesi (Bölüm 13.1)

> **Açık Beyan:** Aşağıdaki fiziksel cihaz ve telefon kamerasıyla QR doğrulama testleri Geliştirici A (**Büşra**) ile birlikte gerçek Android telefonda gerçekleştirilecektir; bu nedenle şimdilik **BEKLİYOR (Yapılmadı)** olarak bırakılmıştır.

| ID | Fiziksel Android Kabul Testi | Durum | Cihaz / Kanıt |
|---|---|---|---|
| AND-01 | Derlenen `MobilSiteYonetim-v1.0.0.apk` dosyasının fiziksel Android telefona kurulup açılması (cihaz modeli ve Android sürümü not edilecek) | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-02 | Aynı Wi-Fi ağında APK içinden canlı merkezi API'ye (`http://<PC_IP>:8000/api/v1`) bağlanma | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-03 | Üç rol (`ADMIN`, `RESIDENT`, `AUDITOR`) ile fiziksel cihazda giriş/çıkış ve uygulama kapanıp açıldığında oturum sıfırlanması | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-04 | Yönetici oturumundan oluşturulan 1.500 TL aidatın diğer cihaz/sakin oturumunda yenilemeyle görünmesi | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-05 | Sakin cihazında gerçek galeriden JPEG/PNG dekont seçme/yükleme ve büyük/uygunsuz dosya reddi kontrolü | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-06 | Onay sonrası oluşan QR kodlu PDF tahsilat makbuzunun Android cihazda indirilip açılması/paylaşılması | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-07 | **Zorunlu P0 QR Testi:** PDF üzerindeki gerçek QR kodun başka ekran/çıktıdan Android telefonun yerleşik kamerasıyla okutularak tarayıcıda geçerli seri numarasının görülmesi + uygulama içi kodla sorgulama | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-08 | Fiziksel cihazda yumuşak klavye açılması, uzun liste kaydırma, Android geri tuşu davranışı ve ekran görüntülerinin `docs/ekranlar/` klasörüne eklenmesi | **BEKLİYOR (Büşra ile yapılacak)** | — |
| AND-09 | Telefonda Wi-Fi/uçak modu kesintisi sırasında hata mesajı ve ağ geri gelince güncel verinin yüklenmesi | **BEKLİYOR (Büşra ile yapılacak)** | — |
