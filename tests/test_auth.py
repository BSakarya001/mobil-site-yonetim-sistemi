"""Kimlik doğrulama, JWT, rol bazlı yetkilendirme ve daire erişim kontrolü testleri."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from src.db import db_session, write_transaction
from src.security import JWT_ALGORITHM, create_access_token
from src.utils import load_settings
from tests.conftest import (
    ADMIN_EMAIL,
    ADMIN_PASS,
    AUDITOR_EMAIL,
    AUDITOR_PASS,
    RESIDENT1_EMAIL,
    RESIDENT_PASS,
)


def test_login_success_and_me_for_all_roles(client: TestClient) -> None:
    for email, password, expected_role in [
        (ADMIN_EMAIL, ADMIN_PASS, "ADMIN"),
        (RESIDENT1_EMAIL, RESIDENT_PASS, "RESIDENT"),
        (AUDITOR_EMAIL, AUDITOR_PASS, "AUDITOR"),
    ]:
        login_resp = client.post(
            "/api/v1/auth/login", json={"email": email, "password": password}
        )
        assert login_resp.status_code == 200
        body = login_resp.json()
        assert body["token_type"] == "bearer"
        assert body["expires_in"] > 0

        me_resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {body['access_token']}"},
        )
        assert me_resp.status_code == 200
        me = me_resp.json()
        assert me["role"] == expected_role
        assert me["email"] == email
        if expected_role == "RESIDENT":
            assert len(me["apartments"]) == 1


def test_login_wrong_password_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": ADMIN_EMAIL, "password": "YanlisParola123!"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"]["code"] == "INVALID_CREDENTIALS"


def test_inactive_user_cannot_login_or_use_token(client: TestClient, resident1_headers: dict[str, str]) -> None:
    # Önce aktifken /me çalışır
    assert client.get("/api/v1/auth/me", headers=resident1_headers).status_code == 200

    # Kullanıcıyı pasife çek
    with db_session() as conn:
        with write_transaction(conn):
            conn.execute("UPDATE users SET active = 0 WHERE email = ?", (RESIDENT1_EMAIL,))

    # Mevcut token artık reddedilmeli
    resp_me = client.get("/api/v1/auth/me", headers=resident1_headers)
    assert resp_me.status_code == 401
    assert resp_me.json()["detail"]["code"] == "INACTIVE_USER"

    # Yeniden giriş de engellenmeli
    resp_login = client.post(
        "/api/v1/auth/login",
        json={"email": RESIDENT1_EMAIL, "password": RESIDENT_PASS},
    )
    assert resp_login.status_code == 401
    assert resp_login.json()["detail"]["code"] == "INACTIVE_USER"


def test_missing_invalid_expired_and_none_alg_jwt_rejected(client: TestClient) -> None:
    # Token yok
    assert client.get("/api/v1/auth/me").status_code == 401

    # Bozuk token
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": "Bearer bozuk.token.degeri"}).status_code
        == 401
    )

    # Süresi dolmuş token
    expired_token, _ = create_access_token(user_id=1, expires_minutes=-5)
    resp_exp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert resp_exp.status_code == 401
    assert resp_exp.json()["detail"]["code"] == "TOKEN_EXPIRED"

    # Alg: none saldırısı
    now = datetime.now(timezone.utc)
    none_token = jwt.encode(
        {"sub": "1", "iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=10)).timestamp())},
        key="",
        algorithm="none",
    )
    resp_none = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {none_token}"})
    assert resp_none.status_code == 401

    # Yanlış gizli anahtar ile imzalanmış token
    wrong_sig = jwt.encode(
        {"sub": "1", "iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=10)).timestamp())},
        key="yanlis-anahtar-1234567890123456789012345",
        algorithm=JWT_ALGORITHM,
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {wrong_sig}"}).status_code == 401


def test_login_rate_limiting(client: TestClient) -> None:
    for _ in range(5):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": ADMIN_EMAIL, "password": "HataliParola123!"},
        )
        assert r.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASS},
    )
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "TOO_MANY_LOGIN_ATTEMPTS"


def test_resident_cannot_escalate_or_call_admin_endpoints(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
) -> None:
    # Sakin yönetici uç noktalarına erişemez
    assert client.post("/api/v1/blocks", json={"name": "C Blok"}, headers=resident1_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/dues/batch",
            json={"period": "2027-01", "due_date": "2027-01-15", "amount_kurus": 100000},
            headers=resident1_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/transactions",
            json={
                "direction": "EXPENSE",
                "category": "Test",
                "amount_kurus": 1000,
                "transaction_date": "2026-12-01",
                "description": "Yetkisiz gider",
            },
            headers=resident1_headers,
        ).status_code
        == 403
    )
    assert client.get("/api/v1/reports/summary", headers=resident1_headers).status_code == 403

    # Rol yükseltme denemesi (extra='forbid' ile reddedilir)
    resp_esc = client.post(
        "/api/v1/users",
        json={
            "ad_soyad": "Sahte Admin",
            "email": "sahte@ornek.site",
            "password": "GucluParola123!",
            "role": "ADMIN",
        },
        headers=admin_headers,
    )
    assert resp_esc.status_code == 422


def test_resident_cannot_access_other_apartment_dues_or_submit_for_other_apartment(
    client: TestClient,
    resident1_headers: dict[str, str],
    resident2_headers: dict[str, str],
) -> None:
    dues1 = client.get("/api/v1/dues", headers=resident1_headers).json()
    dues2 = client.get("/api/v1/dues", headers=resident2_headers).json()

    apt1_id = dues1[0]["apartment_id"]
    apt2_id = dues2[0]["apartment_id"]
    due2_id = dues2[0]["id"]
    assert apt1_id != apt2_id

    # Sakin 1, Sakin 2'nin dairesini sorgulayamaz -> 404
    resp_other = client.get(f"/api/v1/dues?apartment_id={apt2_id}", headers=resident1_headers)
    assert resp_other.status_code == 404

    # Sakin 1, Sakin 2'nin borcuna ödeme bildirimi gönderemez -> 404
    resp_req = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due2_id), "amount_kurus": "50000", "reference": "HAVALE-999"},
        headers=resident1_headers,
    )
    assert resp_req.status_code == 404


def test_auditor_is_strictly_read_only(client: TestClient, auditor_headers: dict[str, str]) -> None:
    # Okuma uç noktaları açık
    assert client.get("/api/v1/dues", headers=auditor_headers).status_code == 200
    assert client.get("/api/v1/payments", headers=auditor_headers).status_code == 200
    assert client.get("/api/v1/transactions", headers=auditor_headers).status_code == 200
    assert client.get("/api/v1/reports/summary", headers=auditor_headers).status_code == 200

    # Yazma uç noktalarının tamamı 403 ile engellenir
    assert client.post("/api/v1/blocks", json={"name": "Denetim Blok"}, headers=auditor_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/dues/batch",
            json={"period": "2027-02", "due_date": "2027-02-15", "amount_kurus": 100000},
            headers=auditor_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/transactions",
            json={
                "direction": "EXPENSE",
                "category": "Bakım",
                "amount_kurus": 5000,
                "transaction_date": "2026-12-01",
                "description": "Denetçi yazamaz",
            },
            headers=auditor_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/payments/manual",
            json={
                "due_id": 1,
                "amount_kurus": 5000,
                "paid_at": "2026-12-01",
                "idempotency_key": "auditor-try-1",
            },
            headers=auditor_headers,
        ).status_code
        == 403
    )


def test_sql_injection_attempt_safely_blocked(client: TestClient, admin_headers: dict[str, str]) -> None:
    # Girişte SQLi denemesi
    sqli_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@ornek.site' OR '1'='1", "password": "any"},
    )
    assert sqli_resp.status_code == 401

    # Filtrede SQLi denemesi
    tx_resp = client.get(
        "/api/v1/transactions",
        params={"category": "Elektrik' OR '1'='1"},
        headers=admin_headers,
    )
    assert tx_resp.status_code == 200
    assert tx_resp.json() == []
