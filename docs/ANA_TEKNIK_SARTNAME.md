# Mobil Site Yönetim Sistemi
## Python tabanlı mobil uygulama — Ana teknik şartname ve 14 günlük geliştirme rehberi

**Sürüm:** 1.1 — QR kodlu makbuz doğrulaması P0 / zorunlu  
**Ekip:** 2 geliştirici (A ve B)  
**Süre:** 2 hafta / 14 takvim günü  
**Hedef platform:** Android (fiziksel telefon ve APK); masaüstü yalnızca geliştirme ve ek demo ortamı  
**Dil:** Python; uygulama arayüzü ve proje dokümantasyonu Türkçe  
**Proje durumu:** Bu belge uygulanacak planı anlatır; tamamlanmış kod, çalıştırılmış test veya üretilmiş APK beyanı değildir.

---

## 1. Projenin amacı ve akademik gereksinimler

Bir konut sitesinde yöneticinin daireleri, aidatları, tahsilatları, giderleri ve talepleri yönetebildiği; site sakininin kendi borçlarını, ödeme bildirimlerini, makbuzlarını ve duyurularını takip edebildiği; denetçinin finansal kayıtları salt okunur inceleyebildiği ortak bir mobil sistem geliştirmek.

### 1.1. Hocanın slaytına uyum

Paylaşılan **Önerilen Proje İskeleti** slaytındaki aşağıdaki yapı ve dosya isimleri korunacaktır:

```text
mbu1-proje/
├── README.md
├── requirements.txt
├── .gitignore
├── main.py
├── data/
│   └── ornek.csv
├── src/
│   ├── __init__.py
│   ├── veri.py
│   ├── model.py
│   └── utils.py
├── tests/
│   └── test_veri.py
└── notebooks/
    └── kesif.ipynb
```

| Slayttaki öğe | Bu projedeki karşılığı |
|---|---|
| `README.md` — ne, neden, nasıl çalıştırılır | A'dan Z'ye kurulum, tasarım kararları, özellikler, ekranlar, veritabanı, analiz, testler, gerçek iş bölümü ve günlük geliştirme kayıtları |
| `requirements.txt` | Geliştirme ortamındaki Python bağımlılıkları ve mobil bağımlılıklar |
| `.gitignore` | Sanal ortam, büyük veri, kişisel dosyalar, yerel DB, gizli anahtarlar, derleme çıktıları |
| `main.py` | `python main.py` ile Flet istemcisinin başlatılması (API ayrı terminalde çalışır) |
| `data/ornek.csv` | Yapay aylık finansal örnek veri; ham/işlenmiş veri ayrımı açıklanır |
| `src/veri.py` | CSV yükleme ve temizleme fonksiyonları; veri doğrulama |
| `src/model.py` | Eğitim ve tahmin metotları içeren basit gider tahmin sınıfı |
| `src/utils.py` | Ortak sunucu/analiz yardımcıları: para, tarih, zamanlayıcı ve güvenli loglama |
| `tests/test_veri.py` | Pytest ile veri yükleme ve temizleme testleri |
| `notebooks/kesif.ipynb` | Keşifsel veri analizi (EDA), görseller ve yorumlar; slaytta 7. hafta denemeleri olarak gösterilen dosya |

Slayt, önerilen bir Python iskeleti sunuyor; tek başına mobil teknoloji, zorunlu özellikler veya notlandırma rubriğini belirlemiyor. Bu belge o iskeleti koruyup mobil sisteme gerekli ek klasörleri önerir. A'dan Z'ye README gereksinimi kullanıcının aktardığı ek öğretmen beklentisidir. Depo adı `site-yonetim-sistemi` önerilir; hoca `mbu1-proje` adını şart koşarsa yalnızca kök klasör adı değiştirilir.

## 2. İki haftalık kapsam — önce çalışan ürün

### 2.1. Zorunlu teslim (MVP)

- Tek site, birden fazla blok ve daire; üç kullanıcı rolü: Yönetici, Sakin, Denetçi.
- Giriş, oturum kapatma ve sunucu taraflı rol/daire yetki kontrolü. Yönetici tarafından sakin hesabı oluşturma/daireye bağlama. Açık kayıt yok.
- Blok ve daire listeleme/ekleme, sakin ilişkilendirme; malik/kiracı ayrımı. Daire geçmiş kayıtlarını koruma.
- Aylık sabit tutarlı toplu aidat oluşturma; dönem, vade ve borç listesi; aynı döneme çift tahakkuk engeli.
- Sakin tarafından havale referansı ve isteğe bağlı dekont görseli gönderme; yöneticinin onay/red işlemi; yönetici tarafından doğrudan manuel ödeme kaydı. Gerçek para transferi yapılmaz.
- Tam ve kısmi ödeme, kalan borç, onaylanan ödemeye bağlı gelir hareketi ve QR kodlu PDF tahsilat makbuzu. Bir işlem bir seçilmiş borca uygulanır.
- Zorunlu QR makbuz doğrulaması (P0): fiziksel Android telefon kamerasından okutma, merkezi sunucuda geçerlilik sorgusu, Türkçe doğrulama sonucu ve mobil uygulamada alternatif kodla sorgulama. 8. gün tamamlanması hedeflenir.
- Gelir-gider kaydı, kategori, tarih ve açıklama; özet kasa bakiyesi, tahsilat oranı, toplam kalan borç.
- Arıza/şikâyet kaydı açma, durum güncelleme ve yönetici notu; duyuru oluşturma ve okuma.
- Denetçi için mevcut finansal özet ve liste ekranlarının salt okunur sürümü (ayrı büyük ekran seti yapılmaz).
- Örnek CSV, EDA, basit gider tahmini, otomatik testler, eksiksiz README, GitHub commit/PR geçmişi ve fiziksel Android telefon testi.
- Hedef: kurulabilir Android APK ve çalışan ortak sunucu; ilk derleme denemesi 1–2. gün, nihai aday 12. gün.

### 2.2. Yalnızca çekirdek teslim geçerse (P1)

- Basit uygulama içi bildirim listesi, ek rapor filtreleri, CSV dışa aktarma; uygulama içi özel kamera tarayıcısı (yerleşik telefon kamerasıyla QR okutma P0 olarak kalır).
- Gecikme tazminatı: kuralın nasıl belirleneceği doğrulanırsa ayrı hesaplama fonksiyonu, tarih testleri ve açık bilgilendirme ile eklenir; çekirdek sürümde vadesi geçmiş borç gösterilir, otomatik ceza kesilmez.

### 2.3. Sonraki sürüm (P2; iki haftalık taahhüt değil)

Anket, misafir giriş QR kodu, ortak alan rezervasyonu ve giriş QR kodu, otomatik dönemsel iş planlayıcı, push bildirim, banka/ödeme sistemi entegrasyonu, metrekare veya arsa payı dağıtımı, bir ödemeyi birden çok borca dağıtma, fazla ödeme/alacak bakiyesi, çoklu site yönetimi, gerçek zamanlı senkronizasyon, gelişmiş makine öğrenmesi, iOS mağaza yayını. E-fatura ve banka dekontu düzenleme bu projenin parçası değildir.

**Kapsam dondurma:** 2. gün sonunda P0 kesinleşir. Yeni özellik ancak iki geliştiricinin onayı, kalan süre ve P0 testlerinin yeşil olmasıyla eklenir. 10. günden itibaren yeni özellik yok; yalnızca hata/teslim çalışması.

## 3. Mimari ve teknoloji seçimi

```mermaid
flowchart TD
    Y[Yönetici Android] --> UI[Flet Python istemcisi]
    S[Sakin Android] --> UI
    D[Denetçi Android] --> UI
    UI -->|HTTP API / JSON; dağıtımda HTTPS| API[FastAPI merkezi sunucu]
    API --> AUTH[Kimlik ve yetki kontrolü]
    AUTH --> SRV[İş kuralları ve veri erişimi]
    SRV --> DB[(Tek merkezi SQLite)]
    SRV --> FILE[Özel dekont ve PDF deposu]
    CSV[data/ornek.csv] --> DATA[src/veri.py]
    DATA --> MODEL[src/model.py]
    DATA --> NB[notebooks/kesif.ipynb]
    MODEL --> NB
```

Telefon başına ayrı SQLite kullanılmaz. Flet istemcisi SQL çalıştırmaz; bütün veri değişiklikleri API üzerinden gerçekleşir. Backend ve mobil istemci ayrı süreçlerdir, ancak aynı GitHub deposunda tutulur. Bu küçük proje için modüler, tek sunuculu mimari yeterlidir; mikroservis, Docker ve ayrı DB sunucusu şart değildir.

| Teknoloji | Karar / gerekçe |
|---|---|
| Python | 3.12 önerilen başlangıç; 1. gün seçilen Flet ve Android paketleriyle uyumu doğrulayıp iki makinede aynı sürümü kullanın |
| Flet | Python ile Android mobil UI; Flutter altyapısını Flet yönetir, Dart geliştirmek gerekmez |
| FastAPI + Uvicorn | Merkezi HTTP API, doğrulama, Swagger/OpenAPI |
| SQLite + Python `sqlite3` | Kurulum yükü düşük; parametreli SQL, kısıtlar ve transaction. ORM/Alembic bu sprintte zorunlu değil |
| Pydantic | API girdi/çıktı doğrulama (FastAPI bağımlılığı) |
| PyJWT + `pwdlib[argon2]` | İmzalı erişim belirteci ve parola özetleme; yalnızca sunucuda |
| HTTPX | Mobil istemcinin API çağrıları; Android paket uyumluluğunu 1. gün test edin |
| `python-multipart` | Dekont görseli içeren form verisi için FastAPI bağımlılığı |
| ReportLab | QR kodlu PDF tahsilat makbuzu; sunucuda, Türkçe karakter uyumlu fontla; ReportLab QR çizim bileşeni, Python `secrets` ile rastgele doğrulama kodu |
| Pandas + Matplotlib | Veri temizleme, analiz ve Notebook; mobil pakete alınmaz |
| Jupyter/ipykernel | Keşif notebook'u; geliştirme ortamında |
| Pytest | Veri, servis, yetki ve API testleri |
| Git + GitHub | Sürüm kontrolü, Issue, PR ve gerçek çalışma kayıtları |

**Sürüm kuralı:** 1. gün uyumlu kütüphane sürümleri gerçek ortamda denenir ve `requirements.txt`, `mobile/pyproject.toml` içinde sabitlenir. Bu belgede doğrulanmamış kesin sürüm numarası verilmez. Bağımlılıkları sprint ortasında sebepsiz yükseltmeyin.

## 4. Nihai depo yapısı ve dosya sahipliği

`[A]` ve `[B]` dosyanın birincil sahibini, `[O]` ortak kararı gösterir. Bir dosyanın sahibi olmayan geliştirici doğrudan değişiklik yapmadan önce haber verir.

```text
site-yonetim-sistemi/
├── README.md                    # [B] editör; A kendi backend/test bölümlerini yazar
├── requirements.txt             # [O] -r mobile/requirements.txt + sunucu/analiz/test
├── .gitignore                   # [O]
├── .env.example                 # [A] yalnız değişken isimleri ve zararsız örnekler
├── main.py                      # [B] kökten Flet istemcisini başlatır
├── data/
│   ├── ornek.csv                # [B] yapay aylık finans verileri
│   ├── ornek_daireler.csv       # [A] isteğe bağlı örnek daire listesi
│   └── ciktilar/                # [B] yerel analiz çıktıları; özel belgeler burada tutulmaz
├── src/
│   ├── __init__.py              # [A] paket tanımı
│   ├── veri.py                  # [B] CSV yükleme/temizleme
│   ├── model.py                 # [B] gider tahmin modeli, fit/predict
│   ├── utils.py                 # [A] sunucu yardımcıları
│   ├── db.py                    # [A] SQLite bağlantısı, şema ve demo seed
│   ├── security.py              # [A] parola hash/JWT ve yetkilendirme
│   ├── fatura.py                # [A] QR kodlu PDF makbuz üretimi
│   ├── schemas.py               # [A] API istek/yanıt modelleri
│   ├── services.py              # [A] daire, sakin, aidat, ödeme, finans kuralları
│   ├── api.py                   # [A] FastAPI giriş noktası ve finans rotaları
│   └── api_iletisim.py          # [B] arıza ve duyuru router'ı (A ile sözleşmeli)
├── mobile/
│   ├── __init__.py              # [B] kök main.py üzerinden import desteği
│   ├── main.py                  # [B] bağımsız APK giriş noktası
│   ├── pyproject.toml           # [B] Flet derleme ayarları
│   ├── requirements.txt         # [B] yalnız mobil Python bağımlılıkları
│   ├── assets/                  # [B] ikonlar ve hafif görseller
│   └── site_ui/
│       ├── __init__.py
│       ├── app.py               # Flet uygulama başlangıcı
│       ├── api_client.py        # HTTPX, token, zaman aşımı, hata eşleme
│       ├── navigation.py        # Rol bazlı ekran geçişleri
│       ├── theme.py             # Ortak tasarım sistemi
│       ├── components.py        # Kartlar, formlar, yükleme/hata durumları
│       ├── utils.py             # İstemciye ait TL/tarih görüntüleme yardımcıları
│       └── screens/
│           ├── __init__.py
│           ├── giris.py
│           ├── ozet.py
│           ├── daireler.py
│           ├── aidatlar.py
│           ├── odemeler.py
│           ├── makbuz_dogrulama.py # [B] doğrulama sonucu ve kodla sorgulama
│           ├── finans.py
│           ├── talepler.py
│           ├── duyurular.py
│           └── profil.py
├── tests/
│   ├── test_veri.py             # [B] slayttaki zorunlu veri testleri
│   ├── test_model.py            # [B] tahmin modeli testleri
│   ├── test_auth.py             # [A] kimlik ve yetki testleri
│   ├── test_finans.py           # [A] aidat, ödeme, kasa testleri
│   ├── test_api.py              # [A] API entegrasyon testleri
│   ├── test_makbuz_qr.py        # [A] QR doğrulama, gizlilik ve yeniden üretim testleri
│   └── test_iletisim.py         # [B] arıza ve duyuru yetki/durum testleri
├── notebooks/
│   └── kesif.ipynb              # [B] EDA ve tahmin değerlendirmesi
├── docs/
│   ├── ANA_TEKNIK_SARTNAME.md   # [O] bu rehberin depo kopyası
│   ├── API_SOZLESMESI.md        # [O] ilk 2 gün ortak sabitlenir
│   ├── VERITABANI.md            # [A] şema, ilişkiler, değişiklikler
│   ├── GELISTIRME_GUNLUGU.md    # [O] her geliştirici kendi günlük kaydını ekler
│   ├── TEST_RAPORU.md           # [O] gerçek test sonuçları ve mobil kontrol
│   └── ekranlar/                # [B] yapay verili ekran görüntüleri
└── .github/
    └── workflows/
        └── tests.yml            # [A] CI, pytest
```

`mobile/` klasörünün tamamı B'nin sorumluluğudur. Gerekmedikçe boş soyut katmanlar eklenmez. `data/ciktilar/`, çalışma zamanı dosya deposu ve DB Git dışında tutulur; boş klasör gerekiyorsa `.gitkeep` eklenir. Sunucu DB ve özel belgeleri örneğin `runtime/` altında, web üzerinden herkese açık olmayan bir dizinde saklar. APK paketleme kökü sadece `mobile/` olur; sunucu kaynak kodu ve sırlar telefona taşınmaz.

**Giriş noktaları:** Kök `main.py`, `mobile.site_ui.app` içindeki ortak `run()` fonksiyonunu çağırır. `mobile/main.py` aynı fonksiyonu `site_ui.app` üzerinden çağırır. İstemci paketi içinde relative import kullanılır; `src` veya sunucu kodu import edilmez.

## 5. Kullanıcı rolleri ve mobil ekranlar

| İşlem | Yönetici | Site sakini | Denetçi |
|---|---|---|---|
| Site finans özeti | Evet | Hayır (kendi borç özeti) | Evet |
| Daire/sakin envanteri | Görüntüle ve yönet | Kendi ilişkisi | Hayır (gerekli finans alanları hariç) |
| Aidat oluşturma | Evet | Hayır | Hayır |
| Borç görüntüleme | Tümü | Kendi dairesi | Finansal kapsamda tümü |
| Ödeme bildirimi gönderme | Hayır | Kendi borcu | Hayır |
| Ödeme onaylama/reddetme ve manuel kayıt | Evet | Hayır | Hayır |
| Makbuz | Yetkili kayıtlar | Kendi makbuzu | Finansal kapsamda, kişisel veriyi azaltarak |
| QR doğrulama | Belge geçerliliği | Belge geçerliliği | Belge geçerliliği |
| Gelir-gider | Görüntüle ve kaydet | Hayır | Görüntüle |
| Arıza/talep | Görüntüle ve güncelle | Kendi talebini oluştur/görüntüle | Hayır |
| Duyuru | Yayınla ve oku | Oku | Oku |

Yönetici kendi sitesindeki sakin hesabını tanımlar, sakin rolünü kullanıcı kendisi seçemez. Malik/kiracı sistem rolü değil, daire ilişkisi türüdür. Sakin yetkisi aktif daire ilişkisiyle doğrulanır; MVP'de eski sakin girişinde geçmiş makbuz erişimi ayrıca tanımlanmadıkça eski daireye erişilmez.

### 5.1. Ekran kapsamı

| Ekran | Yönetici | Sakin | Denetçi |
|---|---|---|---|
| Giriş | Ortak | Ortak | Ortak |
| Özet | Kasa, tahsilat, borç, bekleyen ödeme | Kendi borcu, son duyuru, hızlı işlemler | Kasa, tahsilat, gider |
| Daireler | Blok, daire, sakin oluştur/bağla | Kendi dairesi profil altında | — |
| Aidatlar | Dönem oluştur, borç listesi | Borçlarım | Salt okunur liste |
| Ödemeler | Bekleyenler, onay/red, manuel giriş, makbuz | Ödeme bildir, geçmiş, PDF | Salt okunur tahsilat listesi |
| Makbuz doğrulama | QR/kod sorgulama | QR/kod sorgulama | QR/kod sorgulama |
| Finans | Gelir/gider ekle, filtrele, özet | — | Salt okunur finans |
| Talepler | Liste, detay, durum | Talep oluştur, kendi listesi | — |
| Duyurular | Oluştur, liste | Liste ve detay | Liste |
| Profil | Çıkış ve hesap bilgileri | Çıkış ve hesap bilgileri | Çıkış ve hesap bilgileri |

### 5.2. UI/UX kuralları (B)

- Mobil öncelikli; 360–430 dp genişliğe uyumlu, dikey kaydırılabilir düzen, büyük tıklama alanları ve klavye açıldığında taşmayan form.
- Lacivert (`#18334F`), turkuaz (`#117B79`), açık gri (`#F4F6F8`) ve beyaz; hata/başarı renklerine ek olarak metin/ikon kullan.
- Yönetici alt gezinme: Özet, Finans, Daireler, Menü. Sakin: Ana Sayfa, Aidat, Talepler, Profil. Denetçi: Özet, Finans, Profil. Alt ekranda diğer işlemler erişilebilir olmalı.
- Tarih ve para Türkçe gösterilir; API ISO tarih ve tam sayı kuruş döndürür. Ekranlarda bekliyor/onaylandı/reddedildi metinleri tutarlı.
- Yükleniyor, boş liste, bağlantı hatası, yetkisiz işlem ve tekrar dene durumları bütün ana ekranlarda bulunmalı. Çift tıklama engeli; ağ hatasında hatalı başarı mesajı yok.
- Dekont seçimi/önizleme ve PDF paylaşma/açma işlemleri fiziksel Android cihazda doğrulanır. Platform izinleri yalnız ihtiyaç olduğunda istenir.
- Mock veri sadece geliştirme modunda kullanılabilir; açıkça DEMO etiketi gösterilir, teslimde gerçek API seçili olmalıdır.

## 6. Veritabanı tasarımı (A; B iletişim tablolarının sözleşmesini inceler)

Tek site kabul edilir. Birden fazla site/tenant mantığı eklenmez. Blok ve daire üzerinden ilişkiler korunur. Fiziksel silme yerine pasif kayıt tercih edilir; finans hareketleri silinmez. Tablolar aşağıdaki asgari alanları içerir:

| Tablo | Temel alanlar / kısıtlar |
|---|---|
| `users` | id, ad_soyad, email (unique), password_hash, role (`ADMIN`, `RESIDENT`, `AUDITOR`), active, created_at |
| `blocks` | id, name (unique), active |
| `apartments` | id, block_id (FK), number, floor, active; unique(block_id,number) |
| `apartment_residents` | id, apartment_id, user_id, relation_type (`OWNER`, `TENANT`), start_date, end_date; aynı ilişkiyi çift açma engeli |
| `dues` | id, apartment_id, period (`YYYY-MM`), due_date, amount_kurus, created_by; unique(apartment_id,period), amount > 0 |
| `payment_requests` | id, due_id, resident_id, amount_kurus, reference, attachment_key (nullable), status, reviewed_by, reviewed_at, rejection_reason, created_at |
| `payments` | id, due_id, request_id (nullable, unique), amount_kurus, paid_at, recorded_by, idempotency_key (unique); tutar > 0 |
| `financial_transactions` | id, direction (`INCOME`, `EXPENSE`), category, amount_kurus, transaction_date, description, payment_id (nullable, unique), created_by |
| `receipts` | id, payment_id (unique), receipt_no (unique), verification_token (unique, rastgele), verification_status (`ACTIVE`, `REVOKED`; varsayılan ACTIVE), pdf_status, file_key (nullable), created_at |
| `tickets` | id, apartment_id, user_id, category, title, description, status, admin_note, created_at, updated_at |
| `announcements` | id, title, content, created_by, created_at |
| `audit_logs` | id, actor_id, action, target_type, target_id, created_at, güvenli kısa detay (sır veya belge içeriği yok) |

**DB kuralları:** Her bağlantıda `PRAGMA foreign_keys=ON`, parametreli SQL, unique/check kısıtları, makul busy timeout. Kısa transaction; gerektiğinde WAL (lokal sunucu diski, ağ paylaşımı değil). Şemayı sürüm numarasıyla takip et (`PRAGMA user_version` gibi); demo veri ekleme yeniden çalıştırıldığında çift kayıt oluşturmamalı. Test veritabanı ayrı, geçici dosyada; gerçek/demo DB testler tarafından değiştirilmez.

### 6.1. İlişki diyagramı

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

Makbuz kaydı ödeme ile birlikte oluşur; PDF dosyası daha sonra başarıyla üretilebilir. Gelir-gider defterindeki manuel kayıtların `payment_id` alanı boş olabilir.

## 7. Finans ve ödeme iş kuralları

1. Para SQLite'ta integer kuruş, hesaplama girişlerinde Decimal veya tam sayı dönüşümü. `float` ile finansal hesap yok. 1.500,50 TL = 150050 kuruş. Negatif/sıfır ödeme ve gider reddedilir.
2. Toplu aidat, aktif dairelere dönem ve vade ile oluşturulur. Aynı dönem tekrar istenirse mevcut kayıtlar değiştirilmez; API oluşturulan/atlanan sayıyı döndürür.
3. Kalan borç = tahakkuk tutarı − o borca onaylı ödeme toplamı. Durum: kalan sıfırsa `PAID`; pozitif ve vade geçmişse `OVERDUE`; kısmi ödeme varsa `PARTIAL`; diğer durumda `UNPAID`. `OVERDUE` öncelikli görünür, ödenen tutar ayrıca gösterilir.
4. Sakin yalnız kendi aktif dairesinin açık borcuna bildirim gönderir. Ödeme tutarı kalan borcu aşamaz. Onay bekleyen bildirim borcu düşürmez. Onay sırasında güncel kalan borç yeniden kontrol edilir.
5. Onay işlemi `BEGIN IMMEDIATE` benzeri uygun yazma transaction'ı içinde durum ve bakiye kontrolü, ödeme kaydı, gelir hareketi, makbuz kaydı ve audit log oluşturur; herhangi biri hata verirse tamamı rollback. Tek bildirim tek ödeme; çift onay 409 veya önceki sonucu döndürür, ikinci gelir oluşmaz.
6. Manuel yönetici ödemesi aynı servis mantığını kullanır; istemci tarafından üretilen işlem anahtarıyla tekrar gönderim engellenir. MVP'de fazla ödeme ve ters işlem yok. Hatalı finans kaydı fiziksel silinmez; gerçek üretim kullanımından önce ters işlem özelliği gerekir.
7. Ret halinde gerekçe zorunlu, borç ve kasa değişmez. Yeni bildirim oluşturulabilir.
8. PDF üretimi DB transaction'ı tamamlandıktan sonra yapılır. Hata olursa `PENDING`/`FAILED` durumlu makbuz yeniden üretilebilir; ödeme tekrarlanmaz. Makbuz no DB tarafından benzersiz atanır. PDF yolu tahmin edilebilir olsa bile dosya yalnız yetkili API üzerinden indirilir.
9. QR doğrulama kodu makbuz kaydıyla aynı transaction içinde yalnız bir kez atanır; PDF yeniden üretiminde değişmez. Makbuzda site adı, belge numarası, işlem tarihi, daire/blok, dönem, ödeyen adı, tutar ve açıklama bulunur. Türkçe karakterler doğrulanır; font lisansı kontrol edilir. Başlık **Tahsilat Makbuzu — Akademik Demo**; banka dekontu veya e-fatura değildir.
10. Kasa bakiyesi = defterde onaylı gelirler − giderler (demo açılış bakiyesi varsa gelir olarak ayrıca kaydedilir). Aidat tahakkuku tek başına kasa geliri değildir. Tahsilat oranı = seçilen aidat dönemine ait tahsilat toplamı / o dönemin tahakkuk toplamı × 100; sıfır paydada N/A. Gelir-gider raporu ise işlem tarihine göre hesaplanır. İkisi karıştırılmaz.
11. Vade tarihi `YYYY-MM-DD`, dönem `YYYY-MM`, sunucu zaman damgası UTC ISO 8601; vade karşılaştırması site yerel gününe (Europe/Istanbul) göre. Gecikme cezası MVP kapsamı dışında, hukuki oran veya yöntem varsayılmaz.

### 7.1. Ödeme senaryosu (sunumda gösterilecek)

```mermaid
flowchart TD
    A[Sakin borcunu görüntüler] --> B[Referans ve tutar ile bildirim gönderir]
    B --> C[Onay bekliyor]
    C --> D{Yönetici kontrol eder}
    D -->|Ret ve gerekçe| E[Borç değişmez]
    D -->|Onay| F[Atomik ödeme + gelir + makbuz kaydı]
    F --> G[QR kodlu PDF üretimi]
    G --> H[Sakin güncel borcu ve makbuzu görür]
    H --> I[Telefon kamerasıyla QR okut]
    I --> J[Merkezi sunucuda belge doğrulama]
```

Örnek: 1.500 TL aidat, 500 TL bildirim. Beklerken borç 1.500 TL; onay sonrası borç 1.000 TL, kasa +500 TL; aynı bildirim tekrar onaylanırsa ikinci tahsilat oluşmaz.

### 7.2. Zorunlu QR kodlu makbuz ve doğrulama (P0 — 8. gün)

**Amaç:** PDF üzerindeki QR kod okutulduğunda belgenin sistemde kayıtlı ve geçerli olup olmadığı merkezi sunucu üzerinden kontrol edilir. QR kod bir banka ödeme kodu değildir; para transferi başlatmaz ve tek başına PDF içeriğinin değiştirilmediğini kanıtlamaz.

- A, `secrets.token_urlsafe(32)` ile tahmin edilemeyen doğrulama kodunu oluşturur; DB benzersizlik kısıtı ve çakışmada yeniden üretim uygular. Kod ödeme ID'si, daire numarası veya JWT değildir. Aynı makbuza tekrar PDF oluşturulursa aynı kod ve seri kullanılır. Bir ödeme için tek makbuz.
- A, `src/fatura.py` içinde ReportLab QR çizim bileşeniyle gerçek, okutulabilir QR üretir. QR içeriği yapılandırılabilir `VERIFY_BASE_URL` üzerinden oluşan `/verify/receipts/{token}` adresidir. QR altında seri numarası ve alternatif sorgulama için doğrulama kodu yer alır. PDF kişisel bilgileri içerebilir; QR içeriği ad, daire, tutar, telefon, banka bilgisi veya erişim token'ı içermez.
- A, tarayıcıdan açılabilen Türkçe doğrulama sayfası ve mobil istemci için JSON doğrulama uç noktası sağlar. İkisi aynı servis mantığını çağırır. Geçerli kayıt için yalnız `status: VALID` ve `receipt_no`; iptal/geri çekilmiş veya bulunamayan için genel `INVALID` yanıtı ve açıklama gösterilir. PDF ve ödeme detayları bu açık uç noktalardan erişilemez. Kimlik doğrulamalı mevcut makbuz API'si aynı yetki kontrollerine tabidir.
- B, Flet makbuz listesi/detayında PDF açma, paylaşma, doğrulama bağlantısı ve kodla sorgulama ekranı ekler. P0 QR taraması Android'in yerleşik kamera/QR okuyucusu ile yapılır ve tarayıcı doğrulama sayfası açılır. Aynı telefondaki PDF için uygulamadaki bağlantıyı açma veya kodu yapıştırma alternatifi sağlanır. Uygulama içinde özel kamera tarayıcısı P1'dir; ek Android bağımlılığı ve kamera izni zorunlu değildir. B, gerçek QR'ı fiziksel telefonla başka ekran/çıktı üzerinden okutur.
- Geçersiz kodda veya geri çekilmiş kayıtta başarı gösterilmez. Ağ kesintisinde 'Doğrulanamadı — tekrar deneyin' gösterilir; bu sonuç geçersiz belge anlamına gelmez. Doğrulama durumunun geri çekilmesi finansal ödemeyi iptal etmez; finansal ters işlem bu sürümün dışında kalır. Yönetici için geri çekme ekranı P0 değildir; durum kontrolü test verisiyle doğrulanır.
- `VERIFY_BASE_URL` telefonun erişebileceği sabit sunucu adresi olmalıdır; `localhost` QR'a yazılmaz. Geliştirmede aynı güvenilir Wi-Fi üzerinde yapay veri ile LAN IP kullanılabilir; dış ağda HTTPS gerekir. Sunucu erişilemezse QR canlı doğrulanamaz. Adres değişirse eski QR'ın çalışması için önceki adresin erişilebilir kalması gerekir; demo için sabit adres seçilir.
- Açık doğrulama uç noktalarında istek sınırlaması, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, doğrulama kodlarının erişim/hata loglarına yazılmaması ve kişisel veri sızıntısı kontrolü uygulanır. Doğrulama sayfasında üçüncü taraf analiz/izleme kaynakları bulunmaz.

**8. gün kabul ölçütü:** gerçek QR içeren Türkçe PDF oluşur; telefon kamerası QR'ı okutur; doğru kod geçerli ve seri numarasını gösterir, yanlış/geri çekilmiş kod başarı göstermez; yetkisiz kişi PDF'yi indiremez; tekrar PDF üretimi ikinci ödeme veya yeni QR kodu oluşturmaz. Ekran görüntüsü ve test sonuçları README'ye eklenir.

## 8. API sözleşmesi (iki geliştirici 1–2. gün birlikte)

API tabanı `/api/v1`; istek/yanıt alanları İngilizce snake_case, arayüz Türkçe. Başarılı yanıtlarda Pydantic şemaları; hatalarda ortak `detail` yapısı. `Authorization: Bearer <token>` giriş, sağlık ve aşağıda belirtilen sınırlı makbuz doğrulama uç noktaları dışında gerekir. Aşağıdaki sözleşme başlangıçtır; 2. gün `docs/API_SOZLESMESI.md` içinde tüm şemalar ve örnekler kesinleştirilir, OpenAPI ile uyum kontrol edilir.

| Metot / uç nokta | Yetki | Görev / ana alanlar |
|---|---|---|
| `GET /health` | Açık | Servis ayakta mı (sır/DB bilgisi döndürmez) |
| `POST /auth/login` | Açık | JSON `email,password` → `access_token,token_type,expires_in` |
| `GET /auth/me` | Girişli | id, ad_soyad, role, erişilebilir daireler |
| `GET/POST /blocks` | A | Liste/oluştur: name |
| `GET/POST /apartments` | A | Liste/oluştur: block_id,number,floor |
| `POST /users` | A | Sakin oluştur: ad_soyad,email,password (rol sunucuda RESIDENT) |
| `POST /apartments/{id}/residents` | A | user_id, relation_type, start_date |
| `PATCH /apartments/{id}/residents/{relation_id}` | A | Aktif ilişkiyi end_date ile kapat |
| `GET /dues` | A/S/D | Yetkili borçlar; period, apartment_id filtreleri |
| `POST /dues/batch` | A | period, due_date, amount_kurus |
| `GET /payment-requests` | A/S | Bekleyen veya kendi bildirimleri; status filtresi |
| `POST /payment-requests` | S | multipart: due_id,amount_kurus,reference,attachment (opsiyonel) |
| `POST /payment-requests/{id}/approve` | A | Onay; ödeme, kalan borç, makbuz bilgisi |
| `POST /payment-requests/{id}/reject` | A | reason |
| `GET /payments` | A/S/D | Yetkili tahsilat listesi |
| `POST /payments/manual` | A | due_id,amount_kurus,paid_at,idempotency_key |
| `GET /receipts/verify/{token}` | Açık, sınırlı | JSON `status, receipt_no` (geçerliyse); geçersizde genel 404; kişisel/finansal detay yok; dinamik `{id}` rotasından önce tanımla |
| `GET /verify/receipts/{token}` | Açık, sınırlı | API tabanı dışında Türkçe tarayıcı doğrulama sayfası, geçerli 200 / geçersiz 404 |
| `GET /receipts/{id}` | A/S/D | Yetkili makbuz metadata, doğrulama bağlantısı/kodu |
| `GET /receipts/{id}/pdf` | A/S/D | PDF; yalnız yetkili istek |
| `POST /receipts/{id}/regenerate` | A | Mevcut ödeme için PDF yeniden üret |
| `GET /payment-requests/{id}/attachment` | A/S (kendi) | Özel dekont dosyası, yoksa 404 |
| `GET /transactions` | A/D | Gelir/gider listesi, tarih/kategori filtresi |
| `POST /transactions` | A | Manuel gelir/gider (aidat geliri tekrar eklenmez) |
| `GET /reports/summary` | A/D | Kasa, tahsilat, kalan borç, aylık gelir-gider |
| `GET /reports/my-summary` | S | Kendi borcu, ödeme özeti |
| `GET/POST /tickets` | A/S (POST S) | Yetkili liste / talep oluştur (B) |
| `PATCH /tickets/{id}` | A | status, admin_note (B) |
| `GET/POST /announcements` | A/S/D (POST A) | Liste/yayınla (B) |

Tablodaki A/S/D harfleri burada kullanıcı rollerini (Admin/Sakin/Denetçi) ifade eder, geliştirici adını değil. B'nin yazacağı iletişim uç noktaları ayrıca belirtilmiştir. `/health` örneği tam adres olarak `/api/v1/health` olacaktır. Giriş JSON tercih edildiğinden Swagger tarafında HTTP Bearer güvenlik şeması kullanılır; OAuth2 form örneğiyle karıştırılmaz.

**Örnek `GET /api/v1/dues` yanıtı:**

```json
[
  {
    "id": 42,
    "apartment_id": 7,
    "block_name": "A Blok",
    "apartment_number": "12",
    "period": "2026-11",
    "due_date": "2026-11-10",
    "amount_kurus": 150000,
    "paid_kurus": 50000,
    "remaining_kurus": 100000,
    "status": "OVERDUE"
  }
]
```

**Örnek hata:** `{"detail":{"code":"DUE_ALREADY_PAID","message":"Bu borç kapatılmıştır."}}`.

HTTP: 200/201 başarı, 400 iş kuralı, 401 oturum yok/geçersiz, 403 rol yetkisiz, başka dairenin kaynakları için 404 tercih edilir, 409 çakışma, 422 şema doğrulama, 413 büyük dosya, 415 desteklenmeyen dosya türü. İç hata metni ve stack trace istemciye verilmez. FastAPI'nin varsayılan doğrulama hataları da istemcide ele alınır; tek biçim isteniyorsa A exception handler ekler.

B ilk gün aynı alan adlarıyla mock yanıtlar oluşturur. A sözleşmeyi değiştirirse önce `docs/API_SOZLESMESI.md` ve B ile anlaşma, sonra kod. Entegrasyon testleri her birleşmede çalışır.

## 9. Güvenlik, dosyalar ve gerçek mobil bağlantı

- Parolalar Argon2 ile özetlenir; en az 8 karakterlik demo parola politikası, makul üst sınır, genel giriş hatası. Yönetici/denetçi başlangıç hesapları yerel seed ile; açık kayıt/rol yükseltme yok.
- İmzalı JWT HS256, güçlü rastgele sunucu anahtarı, algoritma sabit, süre kontrolü (ör. 60 dakika). `sub` kullanıcı kimliği; her istekte güncel rol, active ve kaynak ilişkisi sunucuda kontrol edilir. JWT içine kişisel/finansal veri eklenmez. Çıkış token'ı istemciden temizler; sunucuda anlık iptal/refresh MVP kapsamında değil.
- Token MVP'de uygulama belleğinde tutulur; uygulama kapanırsa tekrar giriş yapılır. Düz metin parola/token loglanmaz. Giriş denemesi sınırlandırması (tek sunucu, basit zaman penceresi); dağıtımda daha güçlü koruma gerekir.
- Parametreli SQL, Pydantic doğrulama, rol kontrolü, daire sahipliği/ilişki kontrolü. Kullanıcıdan gelen role veya `user_id` değerine güvenilmez.
- Dekont için JPEG/PNG ve en fazla 5 MB; yalnız dosya uzantısına güvenilmez, imza/başlık doğrulanır, rastgele dosya anahtarı verilir, yükleme boyutu akışta sınırlandırılır. PDF banka dekontu yükleme P1; makbuz PDF indirme P0. Sunucuda özel dosya dizini, herkese açık statik servis yok; indirme yetkisi her istekte kontrol edilir.
- QR doğrulama yalnız belge durumunu ve geçerliyse seri numarasını açığa çıkarır; kişisel veri, tutar, PDF, JWT veya ödeme ID bilgisi dönmez. Kodlar loglanmaz; açık doğrulama uç noktası hız sınırlamalı ve önbelleksizdir.
- `.env`, DB, gerçek isim/telefon, banka dekontu, gizli anahtar, Android imza dosyası, kişisel bilgi ve gerçek ekran görüntüleri GitHub'a girmez. Demo hesapları/yapay veriler gerçek kişilere ait değildir; demo hesap parolası yerelde belirlenir.
- HTTPS dış ağda zorunlu. Yerel HTTP sadece güvenilen, izole geliştirme ağı ve tamamen sahte veriyle; Android açık HTTP izinleri gerekiyorsa sadece test yapılandırmasında, genel release için kapalı. Gerçek kullanıcı/finans verileri bu demo sürüme yüklenmez.
- Bilgisayarda çalışan sunucuya telefondan bağlanmak için aynı Wi-Fi, PC'nin yerel IP adresi ve gerekli port erişimi. `localhost` telefonda telefonun kendisidir. API adresi istemcinin yapılandırılabilir ayarıdır; secret değildir. Firewall tamamen kapatılmaz; gerekiyorsa yalnız özel ağda ilgili porta izin verilir.
- Uzak kullanım gerekirse HTTPS destekli bir merkezi sunucu ve kalıcı DB/dosya diski ayrıca ayarlanır; ücretsiz/geçici dosya sisteminde veri kaybı riski vardır. Bu plan ücretli sunucu satın almayı veya kamuya açık yayın yapmayı zorunlu kılmaz.
- DB yedeği SQLite backup yöntemiyle alınır (çalışan WAL veritabanını yalnız ana dosyayı kopyalayarak yedekleme yok); private makbuz/dosya dizini de korunur. Sunum öncesi ayrı ortamda geri yükleme denenir.

## 10. Veri analizi ve model (B) — hocanın Python dersine doğrudan uyum

`data/ornek.csv` için önerilen şema (aylık site toplamları):

```csv
period,assessed_kurus,collected_kurus,personnel_kurus,energy_kurus,cleaning_kurus,maintenance_kurus,other_kurus
2025-01,8000000,6500000,2500000,1200000,650000,500000,200000
2025-02,8000000,6900000,2500000,1100000,650000,700000,180000
2025-03,8000000,7100000,2500000,950000,650000,450000,210000
```

Bu üç satır format örneğidir; B en az 18 ardışık ay (tercihen 24) için tutarlı yapay veri üretir. `collected_kurus` ilgili tahakkuk dönemine tahsis edilen tahsilattır, işlem tarihi bazlı kasa hareketi değildir. Toplam gider kategorilerin toplamı olarak türetilir. Dataset kaynağı ve üretim mantığı README'de açıklanır; yapay veri gerçek site istatistiği olarak sunulmaz. CSV veri kümesi Notebook için kullanılır, demo DB ile otomatik eşit olduğu varsayılmaz. Canlı raporlar SQLite kayıtlarından gelir.

**`src/veri.py`:** `veri_yukle(path)`, `veri_temizle(df)`; gerekli sütun, geçerli `YYYY-MM`, tekrar eden dönem, eksik değer ve negatif tutar denetimi. Hatalı satırlar sessizce silinmez; belirlenmiş kurala göre hata veya rapor döner. Tarihe göre sıralama yapılır.

**`src/model.py`:** `GiderTahminModeli(window=3)` sınıfı; `fit(series)` son üç geçerli ayı öğrenir, `predict()` bir sonraki ay gider tahminini döndürür. Bu basit hareketli ortalama istatistiksel bir baseline'dır; karmaşık ML iddiası yoktur. En az üç veri, negatif/eksik değer ve fit öncesi predict test edilir.

**`notebooks/kesif.ipynb`:** veri sözlüğü ve amaç → CSV yükleme → `head`, `info`, eksik/tekrar analizi → temizleme → özet istatistik → tahsilat oranı çizgisi, aylık gider çubuk grafiği, kategori gider dağılımı → kronolojik model değerlendirmesi → yorum/sınırlılıklar. İlk aylar eğitim, son 3–6 ay test; her test ayı yalnız geçmiş ayları kullanır, MAE (TL) hesaplanır ve önceki ayı aynen tahmin eden baseline ile karşılaştırılır. Veri sızıntısı yok; sonuçlar uydurulmaz. Notebook kök veya notebook klasöründen çalıştırıldığında doğru göreli yolu kullanır.

Akademik kapsam için model, veri keşfi ve testler gerçek anlamda çalışmalıdır; mobil ürünün içine eğitilmiş model entegre etmek zorunlu kabul edilmez. Hoca özellikle farklı bir makine öğrenmesi algoritması isterse 2. gün kapsam yeniden önceliklendirilmelidir.

## 11. İki geliştiricinin kesin görev paylaşımı

| Sorumluluk | Geliştirici A | Geliştirici B |
|---|---|---|
| Ana rol | Backend, güvenlik, finans | Mobil uygulama, veri bilimi, iletişim modülü |
| Veritabanı | Şema, seed, yedek | Veri sözlüğü ve iletişim ihtiyaçlarını bildirir |
| API | Kimlik, daire, aidat, ödeme, finans, rapor | Arıza ve duyuru API'si, tüm mobil API entegrasyonu |
| İş mantığı | Finans, QR PDF ve doğrulama servisi | İletişim iş kuralları ve gider tahmini |
| QR doğrulama | Kod üretimi, DB, JSON ve tarayıcı sayfası, otomatik test | Flet makbuz/kod sorgulama ekranı, fiziksel telefon taraması ve ekran kanıtı |
| Arayüz | API örnekleri ile destek | Bütün Flet ekranları, navigasyon, tasarım ve fiziksel Android testi |
| Veri/Notebook | Canlı rapor API'si | CSV, veri temizleme, model, EDA |
| Test | Güvenlik, finans, API, CI | Veri, model, iletişim API'si, mobil kabul testleri |
| Dokümantasyon | DB, backend, güvenlik, kendi günlük/test sonuçları | README bütünlüğü, ekranlar, analiz, kurulum, kendi günlük/test sonuçları |
| Teslim | Çalışan sunucu, DB yedeği, demo ortamı | Android APK, kurulum ve ekran görüntüleri |

**İş birliği:** A ve B birbirinin PR'ını inceler. Herkes kendi günlüğünü, testini ve kod açıklamasını yazar; B bütün README'yi sıfırdan tek başına hazırlamakla yükümlü değildir. B'nin iletişim API'si A'nın ortak güvenlik/DB arayüzünü kullanır. A router'ı `src/api.py` içinde bağlar. İki kişi aynı dosyayı aynı anda değiştirmez.

## 12. 14 günlük ayrıntılı çalışma programı

### 1. Hafta — Mimari, giriş ve finans çekirdeği

| Gün | Geliştirici A — Backend/Finans | Geliştirici B — Mobil/Analiz | Ortak kabul ölçütü |
|---|---|---|---|
| 1 | Repo ve DB iskeleti, Python venv, FastAPI `/health`, `.env.example`, temel SQLite bağlantısı | Python/Flet kurulumu, kök ve mobil main, boş giriş ekranı, HTTPX sağlık çağrısı, fiziksel Android bağlantısı ve örnek APK denemesi | Slayt iskeleti var; iki makinede Python sürümü aynı; sağlık isteği başarılı; APK deneme sonucu kayda geçti |
| 2 | Şema, yapay kullanıcı/daire seed, Argon2, login/me, ortak auth bağımlılıkları | Tema, navigasyon, giriş formu, üç rol için özet ekran taslağı, mock API client, APK sorunlarını çözme | QR doğrulama uç noktaları ve sabit doğrulama adresi de sözleşmede belirlenmiş; gerçek giriş ve rol kontrolü çalışıyor; kapsam donduruldu |
| 3 | Blok, daire, sakin oluşturma/ilişki uç noktaları ve ilgili testler | Giriş entegrasyonu, yönetici daire/blok/sakin formları, profil ve çıkış | Yönetici yeni daire ekleyip sakin bağlayabiliyor; sakin kendi ilişkisini görüyor |
| 4 | Toplu aidat tahakkuku, tekrar engeli, daireye göre borç listesi, durum hesaplama | Yönetici aidat oluşturma/listesi, sakin Borçlarım ekranı, tarih ve TL formatları | Bir telefonda oluşturulan aidat diğer sakin oturumunda yenilemeyle görünüyor; çift tahakkuk yok |
| 5 | Ödeme bildirimi, özel dosya yükleme/indirme, onay/red kuralları için başlangıç testleri | Sakin ödeme bildirim formu, referans/tutar, isteğe bağlı görsel seçme, bekleyen ödeme listesi | Sakin bildirim gönderiyor, yönetici listede görüyor; borç henüz düşmüyor |
| 6 | Atomik onay/red, manuel ödeme, idempotency ve kalan borç/gelir, finans testleri | Yönetici ödeme inceleme/onay/red, manuel giriş, sakin ödeme geçmişi; hataları göster | Kısmi ödeme onayında borç ve kasa doğru; ikinci onay gelir üretmiyor |
| 7 | Gelir-gider CRUD'un oluştur/liste kısmı, özet metrikler, hafta 1 testleri, yedek | Finans ve özet ekranları, denetçi salt okunur görünüm, hafta 1 iki rol arası gerçek API testi | **Hafta 1 kapısı:** giriş → aidat → bildirim → onay → güncel borç ve kasa senaryosu iki rol ile çalışıyor |

### 2. Hafta — Belge, iletişim, veri analizi ve teslim

| Gün | Geliştirici A — Backend/Finans | Geliştirici B — Mobil/Analiz | Ortak kabul ölçütü |
|---|---|---|---|
| 8 | ReportLab QR makbuz, seri/kod, doğrulama API ve tarayıcı sayfası, PDF yeniden üretim, güvenli indirme ve QR testleri | Makbuz listesi/açma/paylaşma, kodla doğrulama ekranı, fiziksel Android kamerayla QR okutma | Gerçek QR okunuyor; geçerli/geçersiz sonuç doğru; başka daire PDF indiremiyor; tekrar üretim ikinci ödeme/kod oluşturmuyor |
| 9 | B'nin router incelemesi, ortak yetki/DB desteği, finans filtre ve audit log tamamlama | `api_iletisim.py` ve testleri: arıza oluştur/listesi/durum güncelleme; mobil talep ekranları | Sakin talep açıyor, yönetici çözüyor, sakin durumu görüyor |
| 10 | Rapor, denetçi izinleri, yetki testleri, API dokümantasyonu ve hata standardı | Duyuru API ve ekranları; `data/ornek.csv`, `src/veri.py` ve ilk veri testleri | Duyuru farklı rollerden görülüyor; CSV yükleme/temizleme çalışıyor; yeni özellik donduruldu |
| 11 | Finans ve güvenlik regresyonu, dosya boyutu/erişim testleri, GitHub Actions, şema dokümanı | `src/model.py`, model testleri, `notebooks/kesif.ipynb`, EDA/grafikler/MAE; mobil sorun düzeltme | Notebook baştan sona çalışıyor; testler yeşil; sonuçlar kaydedildi |
| 12 | Temiz DB ile demo seed, yedek/geri yükleme, kurulum komutlarını temiz ortamda doğrula | Android APK adayını derle, fiziksel telefona kur, bağlantı/izin/ekran/QR PDF testi; README ekranları | APK adayının gerçek kurulum/çalışma sonucu belli; merkezi API ile iki oturum başarılı |
| 13 | Uçtan uca test ve hatalar, sunucu teslim rehberi, kendi README/test bölümleri | Uçtan uca test, erişilebilirlik/taşma kontrolü, README ve geliştirme günlüğü düzenleme | İki kişi temiz clone ile kurulum adımlarını doğruluyor; kritik hata yok |
| 14 | Son test, demo DB/yedek, release için PR ve teknik sunum provası | Son APK, ekran görüntüleri, README son kontrolü, demo/sunum provası | **Teslim kapısı:** çalışan API + Android APK + README + EDA/model + test raporu + gerçek GitHub geçmişi |

## 13. Test stratejisi ve kabul kriterleri

Hedef yaklaşık 35–45 anlamlı otomatik senaryo; test sayısı değil iş kuralı ve erişim kapsamı önemlidir. Başarılı test sonucu yalnız çalıştırılarak beyan edilir. Pytest fixture her test için geçici SQLite DB ve özel geçici dosya dizini kullanır. API testleri FastAPI TestClient ile gerçek servis/DB katmanına ulaşır; Android UI testleri fiziksel cihazda manuel kabul listesiyle belgelenir.

## 14. GitHub çalışma düzeni

- `main`: yalnız kararlı, teslim edilebilir sürüm.
- `dev`: entegrasyon dalı.
- Geliştirici A çalışma dalı: `feat/devA-backend` (veya özellik dalları).
- Geliştirici B çalışma dalı: `feat/devB-mobile`.

## 15. README.md — hocanın A'dan Z'ye beklediği belge

README, yalnız proje adı ve kurulum komutu değildir. Hocanın kodu tek tek okumadan ne yapıldığını, neden yapıldığını, nasıl çalıştırıldığını, iki geliştiricinin katkısını ve gerçek sonuçları anlayabileceği ana giriş belgesi olmalıdır.

## 16. Kurulum, çalıştırma ve Android paketleme planı

Python 3.12 önerilir. Sanal ortam `.venv` altında kurulur, bağımlılıklar `requirements.txt` ile yüklenir.

## 17. Teslim ve sunum planı

- GitHub `main` dalında çalışan kaynak kod ve hocanın tam iskeleti.
- A'dan Z'ye `README.md`, gerçek görev/commit/PR geçmişi, ekran görüntüleri ve kurulum adımları.
- Çalışan API ve demo veri hazırlama komutu; gerçek kişisel veri içermeyen ortam.
- Yapay verili gerçek QR kodlu PDF makbuz, çalışan doğrulama API/sayfası, mobil kod sorgulama ve fiziksel Android QR tarama kanıtı.
- Pytest ve Android manuel test raporu; CI ve son commit bilgisi.
- ER diyagramı, API sözleşmesi, geliştirme günlüğü ve yedek/geri yükleme açıklaması.
