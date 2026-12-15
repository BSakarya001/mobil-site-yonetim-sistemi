"""Kalıcı mobil-backend uçtan uca (E2E) entegrasyon testleri.

Bu testler, mobil istemcinin gerçek `SiteApiClient` (HTTPX) sınıfını, izole geçici
SQLite veritabanı üzerinde çalışan gerçek FastAPI + Uvicorn sunucusuna bağlar.
Mock yanıt kullanılmaz; çalışma veritabanına dokunulmaz.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Iterator

import httpx
import pytest

from mobile.site_ui.api_client import ApiError, SiteApiClient

E2E_ADMIN_EMAIL = "admin@ornek.site"
E2E_ADMIN_PASS = "E2eAdmin123!"
E2E_RES1_EMAIL = "sakin1@ornek.site"
E2E_RES2_EMAIL = "sakin2@ornek.site"
E2E_RES_PASS = "E2eSakin123!"
E2E_AUD_EMAIL = "denetci@ornek.site"
E2E_AUD_PASS = "E2eDenetci123!"

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def live_api_server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[dict[str, str]]:
    """Geçici SQLite DB ile gerçek Uvicorn FastAPI sunucusunu başlatır ve test sonunda kapatır."""
    tmp_dir = tmp_path_factory.mktemp("e2e_live_server")
    port = _find_free_port()
    base_root = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env["APP_ENV"] = "test"
    env["JWT_SECRET"] = "e2e-integration-test-secret-key-at-least-32-chars"
    env["TOKEN_MINUTES"] = "60"
    env["DB_PATH"] = str(tmp_dir / "e2e_site.db")
    env["PRIVATE_FILES_DIR"] = str(tmp_dir / "private_files")
    env["BACKUP_DIR"] = str(tmp_dir / "backups")
    env["VERIFY_BASE_URL"] = "http://192.168.1.50:8000"
    env["DEMO_ADMIN_PASSWORD"] = E2E_ADMIN_PASS
    env["DEMO_RESIDENT_PASSWORD"] = E2E_RES_PASS
    env["DEMO_AUDITOR_PASSWORD"] = E2E_AUD_PASS
    env["LOGIN_RATE_LIMIT_MAX_ATTEMPTS"] = "30"
    env["VERIFY_RATE_LIMIT_MAX_REQUESTS"] = "60"

    subprocess.run(
        [sys.executable, "-m", "src.db", "--init-demo"],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    ready = False
    for _ in range(40):
        try:
            r = httpx.get(f"{base_root}/api/v1/health", timeout=1.0)
            if r.status_code == 200:
                ready = True
                break
        except Exception:
            time.sleep(0.25)

    if not ready:
        proc.terminate()
        proc.wait(timeout=5)
        raise RuntimeError("E2E Uvicorn sunucusu başlatılamadı.")

    try:
        yield {
            "root_url": base_root,
            "api_url": f"{base_root}/api/v1",
            "tmp_dir": str(tmp_dir),
        }
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _make_client(api_url: str, email: str | None = None, password: str | None = None) -> SiteApiClient:
    c = SiteApiClient(base_url=api_url, demo_mode=False)
    if email and password:
        c.login(email, password)
    return c


def test_e2e_health_docs_and_openapi_includes_iletisim(live_api_server: dict[str, str]) -> None:
    client = _make_client(live_api_server["api_url"])
    assert client.health() == {"status": "ok"}

    docs_resp = httpx.get(f"{live_api_server['root_url']}/docs", timeout=5.0)
    assert docs_resp.status_code == 200

    openapi = httpx.get(f"{live_api_server['root_url']}/openapi.json", timeout=5.0)
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    assert "/api/v1/tickets" in paths
    assert "/api/v1/tickets/{ticket_id}" in paths
    assert "/api/v1/announcements" in paths
    assert "/api/v1/receipts/verify/{token}" in paths


def test_e2e_roles_login_invalid_credentials_and_token(live_api_server: dict[str, str]) -> None:
    api_url = live_api_server["api_url"]

    admin = _make_client(api_url, E2E_ADMIN_EMAIL, E2E_ADMIN_PASS)
    res1 = _make_client(api_url, E2E_RES1_EMAIL, E2E_RES_PASS)
    aud = _make_client(api_url, E2E_AUD_EMAIL, E2E_AUD_PASS)

    assert admin.current_user and admin.current_user["role"] == "ADMIN"
    assert res1.current_user and res1.current_user["role"] == "RESIDENT"
    assert len(res1.current_user["apartments"]) == 1
    assert aud.current_user and aud.current_user["role"] == "AUDITOR"

    # Hatalı parola -> 401
    bad_client = _make_client(api_url)
    with pytest.raises(ApiError) as exc_pw:
        bad_client.login(E2E_ADMIN_EMAIL, "YanlisParola999!")
    assert exc_pw.value.status_code == 401

    # Geçersiz token -> 401 ve otomatik oturum temizliği
    bad_client._token = "gecersiz.jwt.degeri"  # noqa: SLF001
    with pytest.raises(ApiError) as exc_tok:
        bad_client.get_me()
    assert exc_tok.value.status_code == 401
    assert bad_client.is_authenticated is False


def test_e2e_blocks_apartments_residents_and_role_guards(live_api_server: dict[str, str]) -> None:
    api_url = live_api_server["api_url"]
    admin = _make_client(api_url, E2E_ADMIN_EMAIL, E2E_ADMIN_PASS)
    res1 = _make_client(api_url, E2E_RES1_EMAIL, E2E_RES_PASS)
    aud = _make_client(api_url, E2E_AUD_EMAIL, E2E_AUD_PASS)

    block = admin.create_block("E2E Blok")
    apt = admin.create_apartment(block["id"], "99", 4)
    user = admin.create_resident_user("E2E Sakin", "e2esakin@ornek.site", "E2eYeniSakin123!")
    assert user["role"] == "RESIDENT"

    rel = admin.assign_resident(apt["id"], user["id"], "TENANT", "2026-12-01")
    closed = admin.close_resident_relation(apt["id"], rel["id"], "2026-12-15")
    assert closed["end_date"] == "2026-12-15"

    # Yetki engelleri (Sakin ve Denetçi yazamaz -> 403)
    with pytest.raises(ApiError) as e_res:
        res1.create_block("Yetkisiz Blok")
    assert e_res.value.status_code == 403

    with pytest.raises(ApiError) as e_aud:
        aud.create_block("Denetci Blok")
    assert e_aud.value.status_code == 403


def test_e2e_dues_partial_attachment_approval_full_payment_and_balance(
    live_api_server: dict[str, str], tmp_path: Path
) -> None:
    api_url = live_api_server["api_url"]
    admin = _make_client(api_url, E2E_ADMIN_EMAIL, E2E_ADMIN_PASS)
    res1 = _make_client(api_url, E2E_RES1_EMAIL, E2E_RES_PASS)

    # 1. Toplu aidat oluşturma (1.500 TL) ve çift dönem engeli
    b1 = admin.create_dues_batch("2027-03", "2027-03-20", 150000)
    assert b1["created_count"] >= 4
    b2 = admin.create_dues_batch("2027-03", "2027-03-20", 150000)
    assert b2["created_count"] == 0
    assert b2["skipped_count"] == b1["created_count"]

    summary_before = admin.get_finance_summary()
    cash_before = summary_before["net_cash_kurus"]

    my_dues = res1.list_dues(period="2027-03")
    assert len(my_dues) == 1
    due_id = my_dues[0]["id"]

    # 2. Geçersiz dosya türü (415) ve fazla ödeme (400) engeli
    bad_file = tmp_path / "sahte.jpg"
    bad_file.write_bytes(b"plain-text-not-jpeg")
    with pytest.raises(ApiError) as e_type:
        res1.create_payment_request(due_id, 50000, "E2E-BAD-TYPE", attachment_path=bad_file)
    assert e_type.value.status_code == 415

    with pytest.raises(ApiError) as e_over:
        res1.create_payment_request(due_id, 200000, "E2E-OVER")
    assert e_over.value.status_code == 400

    # 3. 500 TL kısmi ödeme + geçerli PNG dekont
    png_file = tmp_path / "dekont.png"
    png_file.write_bytes(VALID_PNG_BYTES)
    req = res1.create_payment_request(due_id, 50000, "E2E-HAVALE-500", attachment_path=png_file)
    assert req["status"] == "PENDING"
    assert req["has_attachment"] is True

    # Onay öncesi borç düşmez
    assert res1.list_dues(period="2027-03")[0]["remaining_kurus"] == 150000

    # Yönetici dekontu indirebilir
    att_bytes, _fname = admin.download_attachment(req["id"])
    assert att_bytes.startswith(b"\x89PNG")

    # 4. Yönetici onayı -> kalan 1.000 TL, kasa +500 TL, çift onay 409
    approved = admin.approve_payment_request(req["id"])
    assert approved["remaining_kurus"] == 100000
    assert approved["due_status"] == "PARTIAL"
    assert approved["pdf_status"] == "READY"

    with pytest.raises(ApiError) as e_dup:
        admin.approve_payment_request(req["id"])
    assert e_dup.value.status_code == 409

    cash_after_partial = admin.get_finance_summary()["net_cash_kurus"]
    assert cash_after_partial == cash_before + 50000

    # 5. Kalan 1.000 TL manuel ödeme ile tam kapatma + idempotency kontrolü
    full = admin.create_manual_payment(
        due_id, 100000, "2027-03-10", idempotency_key="e2e-manual-2027-03-full", note="Tam kapatma"
    )
    assert full["remaining_kurus"] == 0
    assert full["due_status"] == "PAID"

    with pytest.raises(ApiError) as e_idem:
        admin.create_manual_payment(
            due_id, 100000, "2027-03-10", idempotency_key="e2e-manual-2027-03-full"
        )
    assert e_idem.value.status_code in (400, 409)


def test_e2e_pdf_receipt_qr_verify_privacy_and_regenerate(live_api_server: dict[str, str]) -> None:
    api_url = live_api_server["api_url"]
    root_url = live_api_server["root_url"]
    admin = _make_client(api_url, E2E_ADMIN_EMAIL, E2E_ADMIN_PASS)
    res1 = _make_client(api_url, E2E_RES1_EMAIL, E2E_RES_PASS)
    res2 = _make_client(api_url, E2E_RES2_EMAIL, E2E_RES_PASS)

    payments = res1.list_payments()
    assert len(payments) >= 1
    receipt_id = payments[0]["receipt_id"]
    assert receipt_id is not None

    meta = res1.get_receipt(receipt_id)
    assert meta["pdf_status"] == "READY"
    assert "localhost" not in meta["verification_url"]

    # Sakin 1 PDF indirebilir, Sakin 2 indiremez (404)
    pdf_bytes, filename = res1.download_receipt_pdf(receipt_id)
    assert pdf_bytes.startswith(b"%PDF-")
    assert filename.endswith(".pdf")

    with pytest.raises(ApiError) as e_other:
        res2.download_receipt_pdf(receipt_id)
    assert e_other.value.status_code == 404

    # Açık QR doğrulama (hem doğrudan kod hem tam URL)
    anon = _make_client(api_url)
    v_token = anon.verify_receipt_token(meta["verification_token"])
    assert v_token == {"state": "VALID", "receipt_no": meta["receipt_no"]}

    v_url = anon.verify_receipt_token(meta["verification_url"])
    assert v_url == {"state": "VALID", "receipt_no": meta["receipt_no"]}

    v_bad = anon.verify_receipt_token("gecersiz-e2e-kod-999")
    assert v_bad["state"] == "INVALID"

    # Tarayıcı Türkçe HTML doğrulama sayfası (kişisel veri içermez)
    html_ok = httpx.get(f"{root_url}/verify/receipts/{meta['verification_token']}", timeout=5.0)
    assert html_ok.status_code == 200
    assert "GEÇERLİ BELGE" in html_ok.text
    assert meta["receipt_no"] in html_ok.text
    assert "Ayşe Demo" not in html_ok.text

    # PDF yeniden üretiminde seri no ve QR kodu değişmez
    regen = admin.regenerate_receipt(receipt_id)
    assert regen["receipt_no"] == meta["receipt_no"]
    assert regen["verification_token"] == meta["verification_token"]


def test_e2e_finance_ledger_reports_and_auditor_readonly(live_api_server: dict[str, str]) -> None:
    api_url = live_api_server["api_url"]
    admin = _make_client(api_url, E2E_ADMIN_EMAIL, E2E_ADMIN_PASS)
    res1 = _make_client(api_url, E2E_RES1_EMAIL, E2E_RES_PASS)
    aud = _make_client(api_url, E2E_AUD_EMAIL, E2E_AUD_PASS)

    tx = admin.create_transaction("EXPENSE", "Bahçe Bakım", 35000, "2026-12-14", "E2E bahçe bakımı")
    assert tx["amount_kurus"] == 35000

    aud_txs = aud.list_transactions(direction="EXPENSE", category="Bahçe Bakım")
    assert len(aud_txs) == 1

    aud_summary = aud.get_finance_summary()
    assert "net_cash_kurus" in aud_summary

    with pytest.raises(ApiError) as e_aud_tx:
        aud.create_transaction("EXPENSE", "Yasak", 1000, "2026-12-14", "Denetçi yazamaz")
    assert e_aud_tx.value.status_code == 403

    my_sum = res1.get_my_summary()
    assert my_sum["total_paid_kurus"] >= 150000


def test_e2e_tickets_announcements_and_auditor_ticket_403(live_api_server: dict[str, str]) -> None:
    api_url = live_api_server["api_url"]
    admin = _make_client(api_url, E2E_ADMIN_EMAIL, E2E_ADMIN_PASS)
    res1 = _make_client(api_url, E2E_RES1_EMAIL, E2E_RES_PASS)
    res2 = _make_client(api_url, E2E_RES2_EMAIL, E2E_RES_PASS)
    aud = _make_client(api_url, E2E_AUD_EMAIL, E2E_AUD_PASS)

    # Sakin 1 talep açar
    ticket = res1.create_ticket("Elektrik", "Koridor lambası yanmıyor", "1. kat koridor sensörü arızalı.")
    assert ticket["status"] == "OPEN"

    # Sakin 2 göremez; Denetçi talep listesine erişemez (403)
    assert all(t["id"] != ticket["id"] for t in res2.list_tickets())
    with pytest.raises(ApiError) as e_aud_t:
        aud.list_tickets()
    assert e_aud_t.value.status_code == 403

    # Yönetici talebi günceller
    updated = admin.update_ticket(ticket["id"], status="RESOLVED", admin_note="Lamba değiştirildi.")
    assert updated["status"] == "RESOLVED"
    assert updated["admin_note"] == "Lamba değiştirildi."

    # Duyuru yayınlama ve 3 rolün okuması
    ann = admin.create_announcement("E2E Duyuru", "Su deposu temizliği yapılacaktır.")
    assert any(a["id"] == ann["id"] for a in res1.list_announcements())
    assert any(a["id"] == ann["id"] for a in aud.list_announcements())

    with pytest.raises(ApiError) as e_res_ann:
        res1.create_announcement("Yetkisiz", "Sakin duyuru yayınlayamaz.")
    assert e_res_ann.value.status_code == 403


def test_e2e_network_error_handling_for_api_and_qr() -> None:
    dead_port = _find_free_port()
    offline = SiteApiClient(base_url=f"http://127.0.0.1:{dead_port}/api/v1", demo_mode=False, timeout_seconds=1.5)

    with pytest.raises(ApiError) as exc_net:
        offline.health()
    assert exc_net.value.is_network_error is True

    qr_res = offline.verify_receipt_token("herhangi-bir-token")
    assert qr_res["state"] == "NETWORK_ERROR"
    assert "Doğrulanamadı" in qr_res["message"]
