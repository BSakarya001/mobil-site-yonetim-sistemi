# Veritabanı Tasarımı ve Şema Dokümantasyonu

**Sorumlu:** Geliştirici A (Büşra)  
**Veritabanı Motoru:** SQLite 3 (Python standart `sqlite3` kütüphanesi)  
**Şema Sürümü:** `PRAGMA user_version = 1`  
**Çalışma Kipi:** `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL`, `PRAGMA busy_timeout = 5000`

---

## 1. Tasarım İlkeleri

1. **Tek Merkezi Veritabanı:** Mobil cihazlarda yerel SQLite tutulmaz; tüm okuma/yazma işlemleri merkezi FastAPI sunucusu üzerinden yürütülür.
2. **Finansal Kesinlik:** Tüm para alanları (`amount_kurus`) kuruş cinsinden `INTEGER` olarak saklanır ve `CHECK(amount_kurus > 0)` kısıtına tabidir. `REAL`/`float` kullanılmaz.
3. **Fiziksel Silme Yasağı:** Daireler `active` bayrağıyla pasife alınır; daire-sakin ilişkileri `end_date` ile kapatılır; finansal kayıtlar (`dues`, `payments`, `financial_transactions`, `receipts`) fiziksel olarak silinmez.
4. **Atomik Yazma:** Ödeme onayı ve manuel tahsilat işlemleri `BEGIN IMMEDIATE` transaction bloğu içinde çalışır; herhangi bir hata oluşursa tüm değişiklikler `ROLLBACK` ile geri alınır.
5. **Şema Sürüm Yönetimi:** `src/db.py` içindeki `init_db()` fonksiyonu `PRAGMA user_version` ile şema sürümünü takip eder.

---

## 2. Varlık-İlişki (ER) Diyagramı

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

---

## 3. Tablo Sözlüğü

| Tablo | Sütunlar ve Kısıtlar | Görevi |
|---|---|---|
| `users` | `id` PK, `ad_soyad` NOT NULL, `email` UNIQUE NOCASE, `password_hash`, `role` (`ADMIN`/`RESIDENT`/`AUDITOR`), `active` (0/1), `created_at` | Sistem kullanıcıları ve Argon2 parola özetleri |
| `blocks` | `id` PK, `name` UNIQUE NOCASE, `active` (0/1) | Site blokları |
| `apartments` | `id` PK, `block_id` FK→`blocks`, `number`, `floor`, `active`, `UNIQUE(block_id, number)` | Bloklara bağlı daireler |
| `apartment_residents` | `id` PK, `apartment_id` FK, `user_id` FK, `relation_type` (`OWNER`/`TENANT`), `start_date`, `end_date`, kısmi tekil indeks (`WHERE end_date IS NULL`) | Malik/kiracı geçmişi ve aktif daire sahipliği |
| `dues` | `id` PK, `apartment_id` FK, `period` (`YYYY-MM`), `due_date` (`YYYY-MM-DD`), `amount_kurus > 0`, `created_by` FK, `created_at`, `UNIQUE(apartment_id, period)` | Aylık aidat tahakkukları (çift dönem engelli) |
| `payment_requests` | `id` PK, `due_id` FK, `resident_id` FK, `amount_kurus > 0`, `reference`, `attachment_key`, `status` (`PENDING`/`APPROVED`/`REJECTED`), `reviewed_by` FK, `reviewed_at`, `rejection_reason`, `created_at` | Site sakini ödeme bildirimleri ve özel dekont anahtarı |
| `payments` | `id` PK, `due_id` FK, `request_id` UNIQUE FK, `amount_kurus > 0`, `paid_at`, `recorded_by` FK, `idempotency_key` UNIQUE, `note`, `created_at` | Onaylanmış veya manuel kaydedilmiş tahsilatlar |
| `financial_transactions` | `id` PK, `direction` (`INCOME`/`EXPENSE`), `category`, `amount_kurus > 0`, `transaction_date`, `description`, `payment_id` UNIQUE FK, `created_by` FK, `created_at` | Kasa gelir-gider defteri |
| `receipts` | `id` PK, `payment_id` UNIQUE FK, `receipt_no` UNIQUE, `verification_token` UNIQUE, `verification_status` (`ACTIVE`/`REVOKED`), `pdf_status` (`PENDING`/`READY`/`FAILED`), `file_key`, `created_at` | Makbuz seri no, QR doğrulama kodu ve PDF durumu |
| `tickets` | `id` PK, `apartment_id` FK, `user_id` FK, `category`, `title`, `description`, `status` (`OPEN`/`IN_PROGRESS`/`RESOLVED`/`CLOSED`), `admin_note`, `created_at`, `updated_at` | Arıza ve şikâyet kayıtları (Geliştirici B iletişim modülü için hazır) |
| `announcements` | `id` PK, `title`, `content`, `created_by` FK, `created_at` | Site duyuruları (Geliştirici B iletişim modülü için hazır) |
| `audit_logs` | `id` PK, `actor_id` FK, `action`, `target_type`, `target_id`, `detail`, `created_at` | Hassas veri içermeyen denetim izi |

---

## 4. Komut Satırı Veritabanı İşlemleri

```powershell
# Yalnızca boş tabloları oluştur
.\.venv\Scripts\python.exe -m src.db --init-only

# Tabloları oluştur ve tekrar çalıştırılabilir (idempotent) demo verilerini yükle
.\.venv\Scripts\python.exe -m src.db --init-demo

# WAL uyumlu SQLite Online Backup API ile yedek al
.\.venv\Scripts\python.exe -m src.db --backup runtime\backups\yedek_2026_12_12.db

# Bütünlük kontrolü yaparak yedekten geri yükle
.\.venv\Scripts\python.exe -m src.db --restore runtime\backups\yedek_2026_12_12.db
```

> **Not:** Çalışan bir WAL veritabanını yalnızca `.db` dosyasını kopyalayarak yedeklemek veri kaybına yol açabilir. Bu nedenle yedekleme ve geri yükleme işlemleri `sqlite3.Connection.backup()` API'si ile yapılır; geri yükleme öncesinde `PRAGMA integrity_check` doğrulanır.
