"""API entegrasyon, Swagger, dekont dosya güvenliği ve yol geçişi koruma testleri."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.utils import AppError, MAX_ATTACHMENT_BYTES, safe_private_path

# Geçerli 1x1 PNG baytları
VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_health_and_swagger_endpoints(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    assert client.get("/docs").status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert "/api/v1/receipts/verify/{token}" in openapi.json()["paths"]


def test_attachment_upload_download_permissions_and_validation(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
    resident2_headers: dict[str, str],
) -> None:
    due_id = client.get("/api/v1/dues?period=2026-12", headers=resident1_headers).json()[0]["id"]

    # 1. Sahte uzantılı geçersiz dosya türü (text içeriğe .jpg adı verilmiş) -> 415
    bad_type = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "50000", "reference": "BAD-FILE"},
        files={"attachment": ("sahte.jpg", b"Bu bir resim degildir", "image/jpeg")},
        headers=resident1_headers,
    )
    assert bad_type.status_code == 415
    assert bad_type.json()["detail"]["code"] == "UNSUPPORTED_FILE_TYPE"

    # 2. 5 MB üzeri dosya -> 413
    oversized = VALID_PNG_BYTES + (b"\x00" * (MAX_ATTACHMENT_BYTES + 1024))
    too_big = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "50000", "reference": "BIG-FILE"},
        files={"attachment": ("buyuk.png", oversized, "image/png")},
        headers=resident1_headers,
    )
    assert too_big.status_code == 413
    assert too_big.json()["detail"]["code"] == "FILE_TOO_LARGE"

    # 3. Geçerli PNG dekont yükleme -> 201
    ok_req = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "50000", "reference": "OK-PNG-01"},
        files={"attachment": ("dekont.png", VALID_PNG_BYTES, "image/png")},
        headers=resident1_headers,
    )
    assert ok_req.status_code == 201
    req_id = ok_req.json()["id"]
    assert ok_req.json()["has_attachment"] is True

    # Yönetici ve kendi sakini indirebilir
    assert client.get(f"/api/v1/payment-requests/{req_id}/attachment", headers=admin_headers).status_code == 200
    assert client.get(f"/api/v1/payment-requests/{req_id}/attachment", headers=resident1_headers).status_code == 200

    # Başka sakin indiremez -> 404
    assert client.get(f"/api/v1/payment-requests/{req_id}/attachment", headers=resident2_headers).status_code == 404


def test_path_traversal_protection(tmp_path: Path) -> None:
    base = tmp_path / "private"
    base.mkdir()

    for bad_key in [
        "../secret.txt",
        "attachments/../../etc/passwd",
        "/etc/passwd",
        r"C:\Windows\System32\cmd.exe",
        "attachments/..\\evil.png",
    ]:
        with pytest.raises(AppError):
            safe_private_path(base, bad_key)


def test_transactions_filters_and_resident_my_summary(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
    auditor_headers: dict[str, str],
) -> None:
    # Manuel gider kaydı
    tx = client.post(
        "/api/v1/transactions",
        json={
            "direction": "EXPENSE",
            "category": "Asansör Bakım",
            "amount_kurus": 45000,
            "transaction_date": "2026-12-05",
            "description": "Aylık periyodik asansör bakımı",
        },
        headers=admin_headers,
    )
    assert tx.status_code == 201

    # Tarih ve kategori filtresi (Denetçi tarafından okunur)
    filtered = client.get(
        "/api/v1/transactions",
        params={"direction": "EXPENSE", "category": "Asansör Bakım", "date_from": "2026-12-01"},
        headers=auditor_headers,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["amount_kurus"] == 45000

    # Sakin kişisel özeti
    my_sum = client.get("/api/v1/reports/my-summary", headers=resident1_headers)
    assert my_sum.status_code == 200
    body = my_sum.json()
    assert body["total_dues_kurus"] == 300000  # 2 dönem x 150000
    assert body["total_remaining_kurus"] == 300000
    assert len(body["apartments"]) == 1
