# API Sözleşmesi (v1.0)

**Taban Adres:** `/api/v1` (Tarayıcı QR doğrulama sayfası hariç: `/verify/receipts/{token}`)  
**Biçim:** JSON (`snake_case` alan adları), Türkçe hata mesajları  
**Kimlik Doğrulama:** `Authorization: Bearer <access_token>` (HTTP Bearer — JWT HS256)  
**Swagger / OpenAPI:** `http://127.0.0.1:8000/docs` ve `/openapi.json`

---

## 1. Standart Hata Yapısı ve HTTP Durum Kodları

Tüm iş kuralı, güvenlik ve doğrulama hataları tek tip `detail` nesnesi döndürür:

```json
{
  "detail": {
    "code": "DUE_ALREADY_PAID",
    "message": "Bu borç kapatılmıştır."
  }
}
```

| HTTP Kodu | Anlamı | Örnek Hata Kodları |
|---|---|---|
| `200 OK` | Başarılı okuma/güncelleme/onay | — |
| `201 Created` | Başarılı kayıt oluşturma | — |
| `400 Bad Request` | İş kuralı ihlali | `DUE_ALREADY_PAID`, `AMOUNT_EXCEEDS_REMAINING`, `INVALID_PERIOD`, `INVALID_DATE`, `REASON_REQUIRED`, `WEAK_PASSWORD` |
| `401 Unauthorized` | Oturum yok / geçersiz / süresi dolmuş / pasif hesap | `AUTH_REQUIRED`, `INVALID_CREDENTIALS`, `INVALID_TOKEN`, `TOKEN_EXPIRED`, `INACTIVE_USER` |
| `403 Forbidden` | Rol yetkisiz | `FORBIDDEN` |
| `404 Not Found` | Kayıt yok veya başka daireye ait (bilgi sızıntısı önleme) | `RESOURCE_NOT_FOUND`, `DUE_NOT_FOUND`, `RECEIPT_NOT_FOUND`, `RECEIPT_INVALID` |
| `409 Conflict` | Çift kayıt veya mükerrer işlem | `BLOCK_ALREADY_EXISTS`, `APARTMENT_ALREADY_EXISTS`, `EMAIL_ALREADY_EXISTS`, `RELATION_ALREADY_ACTIVE`, `PAYMENT_REQUEST_ALREADY_REVIEWED`, `DUPLICATE_PAYMENT` |
| `413 Content Too Large` | Dosya 5 MB sınırını aşıyor | `FILE_TOO_LARGE` |
| `415 Unsupported Media Type` | Geçersiz dosya içeriği (JPEG/PNG değil) | `UNSUPPORTED_FILE_TYPE` |
| `422 Unprocessable Entity` | Şema / alan doğrulama hatası (örn. negatif tutar, yasaklı alan) | `VALIDATION_ERROR` |
| `429 Too Many Requests` | Hız sınırı aşıldı | `TOO_MANY_LOGIN_ATTEMPTS`, `RATE_LIMITED` |
| `500 Internal Server Error` | Beklenmeyen sunucu hatası (stack trace gizlenir) | `INTERNAL_ERROR` |

---

## 2. Roller

- **`ADMIN` (Yönetici):** Blok, daire, sakin, toplu aidat, ödeme onay/red, manuel tahsilat, gelir-gider, raporlar, PDF yeniden üretim.
- **`RESIDENT` (Site Sakini):** Yalnız kendi aktif dairelerinin borçları, ödeme bildirimi, dekont, makbuz PDF'i ve kişisel özeti.
- **`AUDITOR` (Denetçi):** Salt okunur borç, tahsilat, makbuz, gelir-gider ve özet rapor erişimi. Yazma işlemleri 403 ile engellenir.

---

## 3. Uç Nokta Listesi

### Sistem ve Kimlik Doğrulama

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/health` | Açık | Servis sağlık kontrolü (`{"status":"ok"}`) |
| `POST` | `/api/v1/auth/login` | Açık | E-posta ve parola ile JWT üretimi |
| `GET` | `/api/v1/auth/me` | Girişli | Kullanıcı profili ve aktif daire listesi |

**Örnek `POST /api/v1/auth/login` İsteği:**
```json
{
  "email": "sakin1@ornek.site",
  "password": "Degistirin_Sakin123!"
}
```

**Örnek Yanıt (`200 OK`):**
```json
{
  "access_token": "<JWT_TOKEN>",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### Site, Daire ve Sakin Yönetimi

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/blocks` | `ADMIN` | Blok listesi |
| `POST` | `/api/v1/blocks` | `ADMIN` | Yeni blok (`{"name": "C Blok"}`) |
| `GET` | `/api/v1/apartments` | `ADMIN` | Daire listesi (`block_id`, `active_only` filtreli) |
| `POST` | `/api/v1/apartments` | `ADMIN` | Yeni daire (`block_id`, `number`, `floor`) |
| `PATCH` | `/api/v1/apartments/{apartment_id}` | `ADMIN` | Daire aktif/pasif güncelleme (`{"active": false}`) |
| `GET` | `/api/v1/users` | `ADMIN` | Kullanıcı listesi |
| `POST` | `/api/v1/users` | `ADMIN` | Sakin hesabı oluştur (`ad_soyad`, `email`, `password`; rol sunucuda sabit `RESIDENT`) |
| `GET` | `/api/v1/apartments/{apartment_id}/residents` | `ADMIN` | Dairenin aktif ve geçmiş sakin ilişkileri |
| `POST` | `/api/v1/apartments/{apartment_id}/residents` | `ADMIN` | Sakin bağla (`user_id`, `relation_type`: `OWNER`/`TENANT`, `start_date`) |
| `PATCH` | `/api/v1/apartments/{apartment_id}/residents/{relation_id}` | `ADMIN` | İlişkiyi `end_date` ile kapat (geçmiş korunur) |

### Aidat ve Borçlar

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/dues` | `ADMIN`, `RESIDENT`, `AUDITOR` | Yetkili borçlar (`period`, `apartment_id` filtreli) |
| `POST` | `/api/v1/dues/batch` | `ADMIN` | Aktif dairelere toplu aidat (`period`, `due_date`, `amount_kurus`) |

**Örnek `GET /api/v1/dues` Yanıtı:**
```json
[
  {
    "id": 1,
    "apartment_id": 1,
    "block_name": "A Blok",
    "apartment_number": "1",
    "period": "2026-11",
    "due_date": "2026-11-10",
    "amount_kurus": 150000,
    "paid_kurus": 50000,
    "remaining_kurus": 100000,
    "status": "OVERDUE"
  }
]
```

### Ödeme Bildirimleri ve Tahsilatlar

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/payment-requests` | `ADMIN`, `RESIDENT` | Ödeme bildirimleri (`status`: `PENDING`/`APPROVED`/`REJECTED`) |
| `POST` | `/api/v1/payment-requests` | `RESIDENT` | `multipart/form-data`: `due_id`, `amount_kurus`, `reference`, `attachment` (opsiyonel JPEG/PNG ≤ 5 MB) |
| `GET` | `/api/v1/payment-requests/{request_id}/attachment` | `ADMIN`, `RESIDENT` (kendi) | Özel dekont dosyasını indir |
| `POST` | `/api/v1/payment-requests/{request_id}/approve` | `ADMIN` | Atomik onay + gelir + makbuz + QR PDF üretimi |
| `POST` | `/api/v1/payment-requests/{request_id}/reject` | `ADMIN` | Gerekçeli ret (`{"reason": "..."}`) |
| `GET` | `/api/v1/payments` | `ADMIN`, `RESIDENT`, `AUDITOR` | Tahsilat geçmişi (`due_id` filtreli) |
| `POST` | `/api/v1/payments/manual` | `ADMIN` | Manuel tahsilat (`due_id`, `amount_kurus`, `paid_at`, `idempotency_key`, `note`) |

### Makbuz ve Zorunlu QR Doğrulama

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/receipts/verify/{token}` | Açık (hız sınırlı) | JSON doğrulama: geçerli `200 {"status":"VALID","receipt_no":"..."}`, geçersiz `404` |
| `GET` | `/verify/receipts/{token}` | Açık (hız sınırlı) | Türkçe tarayıcı doğrulama HTML sayfası (`200` / `404`, kişisel veri içermez) |
| `GET` | `/api/v1/receipts/{receipt_id}` | `ADMIN`, `RESIDENT` (kendi), `AUDITOR` | Makbuz üst verisi ve doğrulama bağlantısı |
| `GET` | `/api/v1/receipts/{receipt_id}/pdf` | `ADMIN`, `RESIDENT` (kendi), `AUDITOR` | QR kodlu PDF indir (`application/pdf`) |
| `POST` | `/api/v1/receipts/{receipt_id}/regenerate` | `ADMIN` | Aynı seri no ve QR kodu ile PDF'i yeniden üret |

### Gelir-Gider ve Finansal Raporlar

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/transactions` | `ADMIN`, `AUDITOR` | Gelir-gider listesi (`direction`, `category`, `date_from`, `date_to`) |
| `POST` | `/api/v1/transactions` | `ADMIN` | Manuel gelir/gider kaydı |
| `GET` | `/api/v1/reports/summary` | `ADMIN`, `AUDITOR` | Kasa bakiyesi, aidat tahsilat oranı, bekleyen bildirimler, aylık karşılaştırma (`period` opsiyonel) |
| `GET` | `/api/v1/reports/my-summary` | `RESIDENT` | Sakin kişisel borç ve bildirim özeti |

### İletişim Modülü (Geliştirici B Sözleşmesi — `src/api_iletisim.py`)

`tickets` ve `announcements` veritabanı tabloları Geliştirici A tarafından `src/db.py` içinde hazırlanmıştır. Geliştirici B aşağıdaki uç noktaları `src/api_iletisim.py` içinde `router = APIRouter()` olarak oluşturduğunda `src/api.py` otomatik olarak `/api/v1` altına bağlayacaktır:

| Metot | Uç Nokta | Yetki | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/tickets` | `ADMIN`, `RESIDENT` | Arıza/talep listesi (sakin yalnız kendi taleplerini görür) |
| `POST` | `/api/v1/tickets` | `RESIDENT` | Yeni arıza/talep oluştur |
| `PATCH` | `/api/v1/tickets/{ticket_id}` | `ADMIN` | Talep durumu (`OPEN`/`IN_PROGRESS`/`RESOLVED`/`CLOSED`) ve `admin_note` güncelle |
| `GET` | `/api/v1/announcements` | `ADMIN`, `RESIDENT`, `AUDITOR` | Duyuru listesi |
| `POST` | `/api/v1/announcements` | `ADMIN` | Yeni duyuru yayınla |
