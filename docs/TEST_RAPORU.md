# Otomatik Test ve Doğrulama Raporu

**Son Test Tarihi:** 2026-12-12  
**Test Sorumlusu:** Geliştirici A (Büşra — `BSakarya001`)  
**Çalışma Ortamı:** Windows, Python `3.12.10`, Pytest `9.2.0`  
**Çalıştırılan Komut:** `.\.venv\Scripts\python.exe -m pytest -v`

---

## 1. Gerçek Otomatik Test Özeti (Backend — Geliştirici A)

| Metrik | Gerçek Değer |
|---|---|
| Toplam Test Fonksiyonu | **24** |
| Başarılı (`passed`) | **24** |
| Başarısız (`failed`) | **0** |
| Atlanan (`skipped`) | **0** |
| Hata (`error`) | **0** |
| Süre | **22.81 saniye** |

> Tüm testler `tmp_path` üzerinde yalıtılmış geçici SQLite veritabanı ve geçici özel dosya dizinleriyle çalıştırılmıştır. Çalışma veritabanına müdahale edilmemiştir.

---

## 2. Test Senaryosu Matrisi

| ID | Test Dosyası | Senaryo | Beklenen | Gerçek Sonuç | Durum |
|---|---|---|---|---|---|
| API-01 | `tests/test_api.py` | Sağlık kontrolü (`/api/v1/health`) ve Swagger (`/docs`, `/openapi.json`) | 200 OK, sır sızdırmama | 200 OK | TAMAMLANDI |
| API-02 | `tests/test_api.py` | Geçersiz dekont türü (415), >5 MB dosya (413), geçerli PNG yükleme ve daire bazlı indirme yetkisi | 415, 413, 201, yetkisiz 404 | Beklenen tüm kodlar doğrulandı | TAMAMLANDI |
| SEC-01 | `tests/test_api.py` | Yol geçişi saldırısı (`../`, `/etc/passwd`, Windows tam yolu) | `AppError` ile engelleme | Tüm vektörler engellendi | TAMAMLANDI |
| FIN-01 | `tests/test_api.py` | Gelir-gider tarih/kategori filtreleri ve sakin kişisel özeti (`/reports/my-summary`) | Doğru filtre ve toplamlar | Doğrulandı | TAMAMLANDI |
| AUTH-01 | `tests/test_auth.py` | 3 rol için başarılı giriş (`ADMIN`, `RESIDENT`, `AUDITOR`) ve `/auth/me` | 200 OK, doğru rol ve daireler | Doğrulandı | TAMAMLANDI |
| AUTH-02 | `tests/test_auth.py` | Hatalı parola ile giriş | 401 `INVALID_CREDENTIALS` | 401 döndü | TAMAMLANDI |
| AUTH-03 | `tests/test_auth.py` | Pasif kullanıcı girişi ve mevcut token reddi | 401 `INACTIVE_USER` | 401 döndü | TAMAMLANDI |
| AUTH-04 | `tests/test_auth.py` | Token yok, bozuk JWT, süresi dolmuş JWT, `alg: none`, yanlış imza | 401 red | Tüm varyantlar 401 döndü | TAMAMLANDI |
| AUTH-05 | `tests/test_auth.py` | Başarısız giriş hız sınırı | 5 deneme sonrası 429 | 429 `TOO_MANY_LOGIN_ATTEMPTS` | TAMAMLANDI |
| AUTH-06 | `tests/test_auth.py` | Rol yükseltme (`role` alanı) ve sakin → yönetici uç noktası engeli | 403 / 422 | Engellendi | TAMAMLANDI |
| AUTH-07 | `tests/test_auth.py` | Başka dairenin borcuna erişim ve ödeme bildirimi engeli | 404 | 404 döndü | TAMAMLANDI |
| AUTH-08 | `tests/test_auth.py` | Denetçinin salt okunur olması | Okuma 200, yazma 403 | Doğrulandı | TAMAMLANDI |
| SEC-02 | `tests/test_auth.py` | SQL Injection denemeleri (giriş ve filtre) | Güvenli red / boş liste | Güvenli | TAMAMLANDI |
| FIN-02 | `tests/test_finans.py` | Para yardımcıları (`float` yasağı, kuruş/TL, sıfır payda `N/A`) | `TypeError` ve doğru biçim | Doğrulandı | TAMAMLANDI |
| FIN-03 | `tests/test_finans.py` | Blok, daire, sakin (malik/kiracı), çift kayıt engeli, geçmiş koruma | 201, 409, geçmiş korunur | Doğrulandı | TAMAMLANDI |
| FIN-04 | `tests/test_finans.py` | Toplu aidat, pasif daire atlama, çift dönem engeli, sıfır/negatif tutar engeli | 422, tekrar dönemde `created=0` | Doğrulandı | TAMAMLANDI |
| FIN-05 | `tests/test_finans.py` | Kısmi/tam ödeme, bekleyen borcu düşürmez, fazla ödeme engeli, çift onay engeli, ret, manuel idempotency, kasa hesabı | 1500→500→1000 TL, kasa +500 TL | Doğrulandı | TAMAMLANDI |
| FIN-06 | `tests/test_finans.py` | Eş zamanlı ödeme onayı (`ThreadPoolExecutor`) | Yalnız 1 onay, 1 ödeme | 1 OK, 1 409, tek ödeme | TAMAMLANDI |
| FIN-07 | `tests/test_finans.py` | Transaction rollback (işlem ortası hata) | Yarım kayıt kalmamalı | Rollback doğrulandı | TAMAMLANDI |
| DB-01 | `tests/test_finans.py` | Tekrar çalıştırılabilir demo seed + SQLite Online Backup/Restore | 0 çift kayıt, yedekten tam geri dönüş | Doğrulandı | TAMAMLANDI |
| QR-01 | `tests/test_makbuz_qr.py` | Türkçe PDF üretimi, benzersiz seri no, `VERIFY_BASE_URL` (localhost yok), QR gizliliği | `%PDF-`, benzersiz token, PII yok | Doğrulandı | TAMAMLANDI |
| QR-02 | `tests/test_makbuz_qr.py` | Açık JSON + Türkçe HTML QR doğrulama, geçersiz ve `REVOKED` kod, güvenlik başlıkları | Geçerli 200, geçersiz/iptal 404, PII yok | Doğrulandı | TAMAMLANDI |
| QR-03 | `tests/test_makbuz_qr.py` | PDF üretim hatası sonrası yeniden üretim (`regenerate`) | Aynı seri no ve QR kodu, tek ödeme | Doğrulandı | TAMAMLANDI |
| QR-04 | `tests/test_makbuz_qr.py` | Yetkisiz PDF erişimi (401/404) ve açık QR doğrulama hız sınırı (429) | 401, 404, 429 | Doğrulandı | TAMAMLANDI |

---

## 3. Canlı CLI ve Geçici Sunucu Doğrulaması (İzole Geçici Dizin)

`2026-12-12` tarihinde çalışma veritabanına dokunmadan geçici `tempfile.TemporaryDirectory()` ortamında aşağıdaki canlı doğrulamalar başarıyla gerçekleştirilmiştir:

| Doğrulama | Komut / İstek | Gerçek Sonuç | Durum |
|---|---|---|---|
| İlk Demo Seed | `python -m src.db --init-demo` | `users=4, blocks=2, apartments=4, relations=2, dues=8, transactions=3, announcements=1` | TAMAMLANDI |
| İdempotent Tekrar Seed | `python -m src.db --init-demo` (2. kez) | Tüm sayaçlar `0` (çift kayıt yok) | TAMAMLANDI |
| Online Yedekleme | `python -m src.db --backup <tmp>` | WAL uyumlu yedek oluşturuldu | TAMAMLANDI |
| Bütünlüklü Geri Yükleme | `python -m src.db --restore <tmp>` | `PRAGMA integrity_check` geçti ve geri yüklendi | TAMAMLANDI |
| Canlı Uvicorn Sağlık | `GET http://127.0.0.1:8017/api/v1/health` | `200 OK` `{"status": "ok"}` | TAMAMLANDI |
| Canlı Swagger & OpenAPI | `GET /docs`, `GET /openapi.json` | `200 OK`, `25` kayıtlı API yolu; sunucu güvenli kapatıldı | TAMAMLANDI |

---

## 4. Geliştirici B ve Fiziksel Android Kabul Testleri (Henüz Yapılmadı)

| Alan | Sorumlu | Durum |
|---|---|---|
| Veri temizleme ve tahmin modeli testleri (`test_veri.py`, `test_model.py`) | Geliştirici B (Solin) | BEKLİYOR |
| Arıza ve duyuru API testleri (`test_iletisim.py`) | Geliştirici B (Solin) | BEKLİYOR |
| Fiziksel Android telefon kamerasıyla gerçek QR okutma testi | Geliştirici B (Solin) | DOĞRULANAMADI (Fiziksel cihaz ve mobil istemci B kapsamında) |
| Android APK kurulum ve uçtan uca mobil kabul listesi | Geliştirici B (Solin) | BEKLİYOR |
