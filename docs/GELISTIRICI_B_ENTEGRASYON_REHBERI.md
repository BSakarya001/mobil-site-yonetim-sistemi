# Geliştirici B (Solin) — Backend Entegrasyon Rehberi

Bu rehber, Geliştirici B'nin Flet mobil uygulamasını ve `src/api_iletisim.py` modülünü Geliştirici A tarafından tamamlanan merkezi FastAPI + SQLite backend'e sorunsuz biçimde bağlaması için hazırlanmıştır.

---

## 1. Backend Sunucusunu Yerelde Çalıştırma

```powershell
# 1. .env.example dosyasını .env olarak kopyalayın ve parolaları belirleyin
Copy-Item .env.example .env

# 2. Veritabanını ve yapay demo verilerini hazırlayın (tekrar çalıştırılabilir)
.\.venv\Scripts\python.exe -m src.db --init-demo

# 3. Masaüstü geliştirme için sunucuyu başlatın
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000

# Fiziksel Android telefon testi için (aynı Wi-Fi ağı, yalnız yapay demo verisiyle):
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 0.0.0.0 --port 8000
```

- **Swagger Arayüzü:** `http://127.0.0.1:8000/docs`
- **Sağlık Kontrolü:** `http://127.0.0.1:8000/api/v1/health`

### Demo Hesapları (Yapay Veri)

Parolalar `.env` dosyasındaki `DEMO_*_PASSWORD` değişkenlerinden alınır (`.env` ayarlanmadıysa geliştirme varsayılanları kullanılır):

| Rol | E-posta | Açıklama |
|---|---|---|
| `ADMIN` | `admin@ornek.site` | Site yöneticisi |
| `RESIDENT` | `sakin1@ornek.site` | A Blok Daire 1 — Malik (`OWNER`) |
| `RESIDENT` | `sakin2@ornek.site` | A Blok Daire 2 — Kiracı (`TENANT`) |
| `AUDITOR` | `denetci@ornek.site` | Denetçi (salt okunur) |

---

## 2. Flet + HTTPX Mobil İstemci Entegrasyonu

1. **Taban URL:** Masaüstünde `http://127.0.0.1:8000/api/v1`, fiziksel Android telefonda bilgisayarın yerel IP adresi (`http://192.168.x.x:8000/api/v1`). `localhost` telefonda telefonun kendisini gösterir!
2. **Giriş Akışı:**
   - `POST /api/v1/auth/login` → JSON `{"email": "...", "password": "..."}` gönderin.
   - Dönen `access_token` değerini uygulama belleğinde saklayın ve sonraki tüm yetkili isteklerde `Authorization: Bearer <access_token>` başlığına ekleyin.
   - Ardından `GET /api/v1/auth/me` çağırarak kullanıcının rolünü (`ADMIN` / `RESIDENT` / `AUDITOR`) ve `apartments` listesini alıp rol bazlı navigasyonu açın.
3. **Para ve Tarih Biçimi:**
   - Backend tüm tutarları kuruş tam sayı (`int`) olarak döndürür (örn. `150000` = `1.500,00 TL`).
   - Backend tüm tarihleri ISO 8601 (`YYYY-MM-DD` veya UTC timestamp) olarak döndürür.
4. **Hata Yönetimi:**
   - Hata yanıtlarında `response.json()["detail"]["message"]` alanını doğrudan Türkçe kullanıcı bildirimi olarak gösterebilirsiniz.
   - `401` döndüğünde kullanıcıyı giriş ekranına yönlendirin.
5. **Dosya Yükleme ve İndirme:**
   - Dekont yüklerken `POST /api/v1/payment-requests` uç noktasına `multipart/form-data` gönderin (`due_id`, `amount_kurus`, `reference`, opsiyonel `attachment`). Yalnızca JPEG/PNG ve en fazla 5 MB kabul edilir.
   - PDF makbuz indirmek için `GET /api/v1/receipts/{receipt_id}/pdf` isteğine `Authorization: Bearer <token>` ekleyin ve gelen `application/pdf` baytlarını telefonda kaydedip açın/paylaşın.
6. **QR Kod Doğrulama Ekranı (`makbuz_dogrulama.py`):**
   - Kullanıcı kamerayla PDF üzerindeki QR'ı okuttuğunda tarayıcı doğrudan `{VERIFY_BASE_URL}/verify/receipts/{token}` sayfasını açar.
   - Mobil uygulama içi alternatif kod sorgulama ekranında `GET /api/v1/receipts/verify/{token}` uç noktasını çağırın:
     - `200 OK`: `{"status": "VALID", "receipt_no": "MKB-..."}` → Geçerli makbuz.
     - `404 Not Found`: Geçersiz veya iptal edilmiş makbuz.
     - Ağ hatası / zaman aşımı: **"Doğrulanamadı — tekrar deneyin"** gösterin (geçersiz belge olarak işaretlemeyin).

---

## 3. `src/api_iletisim.py` Geliştirme Rehberi

`tickets` ve `announcements` tabloları `src/db.py` içinde hazırdır. `src/api.py` uygulaması açılırken `src.api_iletisim.router` nesnesini otomatik olarak `/api/v1` ön ekiyle bağlar.

`src/api_iletisim.py` içinde doğrudan kullanabileceğiniz ortak yardımcılar:

```python
from fastapi import APIRouter, Depends
from src.db import db_session, write_audit_log, write_transaction
from src.security import CurrentUser, ensure_apartment_access, require_roles
from src.utils import AppError, utc_now_iso

router = APIRouter(tags=["İletişim"])

@router.get("/announcements")
def list_announcements(_user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT", "AUDITOR"))):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM announcements ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]
```

Bu sayede kimlik doğrulama, rol kontrolü, daire erişim kontrolü ve atomik veritabanı yazımı için ek kod tekrarı yapmanıza gerek kalmaz.
