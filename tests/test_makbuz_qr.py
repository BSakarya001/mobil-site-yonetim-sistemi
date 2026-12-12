"""QR kodlu PDF tahsilat makbuzu, Türkçe karakter desteği, gizlilik, yeniden üretim
ve merkezi doğrulama (JSON + Türkçe HTML) otomatik testleri.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src import fatura
from src.db import db_session, write_transaction


def _create_approved_receipt(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
    amount_kurus: int = 50000,
    ref: str = "QR-TEST-01",
) -> dict:
    due_id = client.get("/api/v1/dues?period=2026-12", headers=resident1_headers).json()[0]["id"]
    req = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": str(amount_kurus), "reference": ref},
        headers=resident1_headers,
    )
    assert req.status_code == 201
    req_id = req.json()["id"]

    app_resp = client.post(f"/api/v1/payment-requests/{req_id}/approve", headers=admin_headers)
    assert app_resp.status_code == 200
    return app_resp.json()


def test_pdf_generation_turkish_support_unique_serial_and_qr_url(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
) -> None:
    r1 = _create_approved_receipt(client, admin_headers, resident1_headers, 50000, "TR-ÖÇŞĞÜİ-01")
    r2 = _create_approved_receipt(client, admin_headers, resident1_headers, 50000, "TR-ÖÇŞĞÜİ-02")

    assert r1["pdf_status"] == "READY"
    assert r2["pdf_status"] == "READY"
    assert r1["receipt_no"] != r2["receipt_no"]
    assert r1["verification_token"] != r2["verification_token"]
    assert len(r1["verification_token"]) >= 32

    # QR doğrulama adresi localhost olmamalı; yapılandırılan VERIFY_BASE_URL kullanılmalı
    assert r1["verification_url"].startswith("http://192.168.1.50:8000/verify/receipts/")
    assert "localhost" not in r1["verification_url"]

    # QR kodu içinde kişisel bilgi, daire no, tutar veya JWT olmamalı
    token = r1["verification_token"]
    assert "Ayşe" not in token
    assert "50000" not in token
    assert "eyJ" not in token

    # PDF indirme ve geçerli PDF başlığı kontrolü
    pdf_resp = client.get(f"/api/v1/receipts/{r1['receipt_id']}/pdf", headers=resident1_headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")
    assert len(pdf_resp.content) > 1500


def test_public_qr_verification_json_and_html_privacy_and_revoked(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
) -> None:
    approved = _create_approved_receipt(client, admin_headers, resident1_headers, 50000, "QR-PRIV-01")
    token = approved["verification_token"]
    receipt_no = approved["receipt_no"]
    receipt_id = approved["receipt_id"]

    # 1. Geçerli JSON doğrulama: YALNIZCA status ve receipt_no dönmeli
    json_ok = client.get(f"/api/v1/receipts/verify/{token}")
    assert json_ok.status_code == 200
    assert json_ok.headers.get("cache-control") == "no-store"
    assert json_ok.headers.get("referrer-policy") == "no-referrer"
    data = json_ok.json()
    assert set(data.keys()) == {"status", "receipt_no"}
    assert data["status"] == "VALID"
    assert data["receipt_no"] == receipt_no

    # 2. Geçerli Türkçe HTML tarayıcı sayfası: kişisel veri / tutar / PDF linki olmamalı
    html_ok = client.get(f"/verify/receipts/{token}")
    assert html_ok.status_code == 200
    assert html_ok.headers.get("cache-control") == "no-store"
    assert html_ok.headers.get("referrer-policy") == "no-referrer"
    assert "GEÇERLİ BELGE" in html_ok.text
    assert receipt_no in html_ok.text
    assert "Ayşe Demo" not in html_ok.text
    assert "sakin1@ornek.site" not in html_ok.text
    assert "500,00" not in html_ok.text
    assert "/pdf" not in html_ok.text

    # 3. Geçersiz kod -> 404 (JSON ve HTML)
    json_bad = client.get("/api/v1/receipts/verify/gecersiz-rastgele-kod-123456")
    assert json_bad.status_code == 404
    html_bad = client.get("/verify/receipts/gecersiz-rastgele-kod-123456")
    assert html_bad.status_code == 404
    assert "GEÇERSİZ BELGE" in html_bad.text
    assert "GEÇERLİ BELGE" not in html_bad.text

    # 4. İptal edilmiş (REVOKED) makbuz -> geçersiz gibi 404 dönmeli
    with db_session() as conn:
        with write_transaction(conn):
            conn.execute(
                "UPDATE receipts SET verification_status = 'REVOKED' WHERE id = ?",
                (receipt_id,),
            )

    assert client.get(f"/api/v1/receipts/verify/{token}").status_code == 404
    rev_html = client.get(f"/verify/receipts/{token}")
    assert rev_html.status_code == 404
    assert "GEÇERSİZ BELGE" in rev_html.text


def test_pdf_failure_and_safe_regeneration_keeps_same_token_and_single_payment(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PDF üretimi başarısız olursa ödeme korunur; yeniden üretim aynı QR ve seri noyu korur."""
    original_gen = fatura.generate_receipt_pdf

    def _boom(*args, **kwargs):
        raise OSError("Disk yazma simülasyon hatası")

    monkeypatch.setattr("src.services.generate_receipt_pdf", _boom)

    approved = _create_approved_receipt(client, admin_headers, resident1_headers, 50000, "PDF-FAIL-01")
    assert approved["pdf_status"] == "FAILED"
    receipt_id = approved["receipt_id"]
    orig_no = approved["receipt_no"]
    orig_token = approved["verification_token"]

    # PDF henüz hazır değil -> 404
    assert client.get(f"/api/v1/receipts/{receipt_id}/pdf", headers=admin_headers).status_code == 404

    # Hata düzeldiğinde yeniden üretim çalışır
    monkeypatch.setattr("src.services.generate_receipt_pdf", original_gen)
    regen = client.post(f"/api/v1/receipts/{receipt_id}/regenerate", headers=admin_headers)
    assert regen.status_code == 200
    assert regen.json()["pdf_status"] == "READY"
    assert regen.json()["receipt_no"] == orig_no
    assert regen.json()["verification_token"] == orig_token

    # İkinci ödeme oluşmamış olmalı
    payments = client.get("/api/v1/payments", headers=admin_headers).json()
    assert len(payments) == 1

    # PDF artık indirilebilir
    pdf_resp = client.get(f"/api/v1/receipts/{receipt_id}/pdf", headers=resident1_headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")


def test_unauthorized_receipt_access_and_verify_rate_limit(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
    resident2_headers: dict[str, str],
    auditor_headers: dict[str, str],
) -> None:
    approved = _create_approved_receipt(client, admin_headers, resident1_headers, 50000, "AUTH-PDF-01")
    receipt_id = approved["receipt_id"]

    # Token yok -> 401
    assert client.get(f"/api/v1/receipts/{receipt_id}/pdf").status_code == 401
    # Başka sakin (Sakin 2) -> 404
    assert client.get(f"/api/v1/receipts/{receipt_id}", headers=resident2_headers).status_code == 404
    assert client.get(f"/api/v1/receipts/{receipt_id}/pdf", headers=resident2_headers).status_code == 404
    # Denetçi okuyabilir ancak yeniden üretemez (403)
    assert client.get(f"/api/v1/receipts/{receipt_id}/pdf", headers=auditor_headers).status_code == 200
    assert client.post(f"/api/v1/receipts/{receipt_id}/regenerate", headers=auditor_headers).status_code == 403

    # Açık doğrulama hız sınırı (test_env'de 15 istek)
    for _ in range(15):
        client.get("/api/v1/receipts/verify/test-rate-limit-token")
    limited = client.get("/api/v1/receipts/verify/test-rate-limit-token")
    assert limited.status_code == 429
