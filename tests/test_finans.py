"""Finansal kurallar, site/daire/sakin yönetimi, aidat, ödeme, eş zamanlı onay,
transaction rollback, gelir-gider, yedekleme ve idempotent seed testleri.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.db import (
    backup_database,
    db_session,
    restore_database,
    seed_demo_data,
    write_transaction,
)
from src.services import approve_payment_request
from src.security import CurrentUser
from src.utils import (
    AppError,
    calculate_collection_rate,
    kurus_to_tl_str,
    tl_to_kurus,
)


def test_financial_money_helpers_forbid_float() -> None:
    assert tl_to_kurus("1500.50") == 150050
    assert tl_to_kurus("1500,50") == 150050
    assert tl_to_kurus(Decimal("250.00")) == 25000
    assert tl_to_kurus(100) == 10000
    assert kurus_to_tl_str(150050) == "1.500,50 TL"
    assert kurus_to_tl_str(0) == "0,00 TL"

    with pytest.raises(TypeError):
        tl_to_kurus(1500.50)  # type: ignore[arg-type]

    # Sıfır payda N/A kontrolü
    assert calculate_collection_rate(0, 0) == (None, "N/A")
    assert calculate_collection_rate(50000, 150000) == ("33.33", "%33,33")


def test_blocks_apartments_and_residents_lifecycle(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    # Blok oluşturma ve çift blok engeli
    r1 = client.post("/api/v1/blocks", json={"name": "C Blok"}, headers=admin_headers)
    assert r1.status_code == 201
    block_id = r1.json()["id"]

    r_dup = client.post("/api/v1/blocks", json={"name": "C Blok"}, headers=admin_headers)
    assert r_dup.status_code == 409

    # Daire oluşturma ve çift daire engeli
    a1 = client.post(
        "/api/v1/apartments",
        json={"block_id": block_id, "number": "10", "floor": 3},
        headers=admin_headers,
    )
    assert a1.status_code == 201
    apt_id = a1.json()["id"]

    a_dup = client.post(
        "/api/v1/apartments",
        json={"block_id": block_id, "number": "10", "floor": 3},
        headers=admin_headers,
    )
    assert a_dup.status_code == 409

    # Yeni sakin oluşturma (rol daima RESIDENT)
    u1 = client.post(
        "/api/v1/users",
        json={
            "ad_soyad": "Zeynep Demo",
            "email": "zeynep@ornek.site",
            "password": "GucluParola123!",
        },
        headers=admin_headers,
    )
    assert u1.status_code == 201
    assert u1.json()["role"] == "RESIDENT"
    user_id = u1.json()["id"]

    # Malik ilişkisi bağlama ve çift aktif ilişki engeli
    rel = client.post(
        f"/api/v1/apartments/{apt_id}/residents",
        json={"user_id": user_id, "relation_type": "OWNER", "start_date": "2026-03-01"},
        headers=admin_headers,
    )
    assert rel.status_code == 201
    rel_id = rel.json()["id"]

    rel_dup = client.post(
        f"/api/v1/apartments/{apt_id}/residents",
        json={"user_id": user_id, "relation_type": "OWNER", "start_date": "2026-03-02"},
        headers=admin_headers,
    )
    assert rel_dup.status_code == 409

    # İlişkiyi kapatma (geçmiş kayıt korunur)
    closed = client.patch(
        f"/api/v1/apartments/{apt_id}/residents/{rel_id}",
        json={"end_date": "2026-10-01"},
        headers=admin_headers,
    )
    assert closed.status_code == 200
    assert closed.json()["end_date"] == "2026-10-01"

    history = client.get(f"/api/v1/apartments/{apt_id}/residents", headers=admin_headers).json()
    assert len(history) == 1
    assert history[0]["end_date"] == "2026-10-01"


def test_batch_dues_duplicate_period_negative_zero_and_inactive_apartment(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    # Negatif ve sıfır tutar engeli
    assert (
        client.post(
            "/api/v1/dues/batch",
            json={"period": "2027-01", "due_date": "2027-01-15", "amount_kurus": 0},
            headers=admin_headers,
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/dues/batch",
            json={"period": "2027-01", "due_date": "2027-01-15", "amount_kurus": -50000},
            headers=admin_headers,
        ).status_code
        == 422
    )

    # Bir daireyi pasif yap (toplu aidatta atlanmalı)
    apts = client.get("/api/v1/apartments", headers=admin_headers).json()
    inactive_apt_id = apts[-1]["id"]
    assert (
        client.patch(
            f"/api/v1/apartments/{inactive_apt_id}",
            json={"active": False},
            headers=admin_headers,
        ).status_code
        == 200
    )

    # İlk toplu tahakkuk
    batch1 = client.post(
        "/api/v1/dues/batch",
        json={"period": "2027-01", "due_date": "2027-01-20", "amount_kurus": 175000},
        headers=admin_headers,
    )
    assert batch1.status_code == 201
    assert batch1.json()["created_count"] == len(apts) - 1
    assert batch1.json()["skipped_count"] == 0

    # Aynı dönem tekrar istenirse çift aidat oluşmaz
    batch2 = client.post(
        "/api/v1/dues/batch",
        json={"period": "2027-01", "due_date": "2027-01-20", "amount_kurus": 200000},
        headers=admin_headers,
    )
    assert batch2.status_code == 201
    assert batch2.json()["created_count"] == 0
    assert batch2.json()["skipped_count"] == len(apts) - 1


def test_partial_full_overpayment_rejection_and_cash_balance(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
) -> None:
    # Tahakkuk kasa geliri değildir — başlangıç kasasını kaydet
    summary_before = client.get("/api/v1/reports/summary", headers=admin_headers).json()
    cash_before = summary_before["net_cash_kurus"]
    # Demo: 1000000 gelir - (185000 + 120000) gider = 695000 kuruş
    assert cash_before == 695000

    # Sakin 1'in 2026-12 dönemine ait 150.000 kuruşluk borcunu al
    dues = client.get("/api/v1/dues?period=2026-12", headers=resident1_headers).json()
    assert len(dues) == 1
    due_id = dues[0]["id"]
    assert dues[0]["remaining_kurus"] == 150000

    # 1. Fazla ödeme bildirimi engeli
    over_resp = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "160000", "reference": "FAZLA-01"},
        headers=resident1_headers,
    )
    assert over_resp.status_code == 400
    assert over_resp.json()["detail"]["code"] == "AMOUNT_EXCEEDS_REMAINING"

    # 2. 500 TL (50000 kuruş) kısmi ödeme bildirimi — onay beklerken borç düşmez!
    req1 = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "50000", "reference": "HAVALE-500"},
        headers=resident1_headers,
    )
    assert req1.status_code == 201
    req1_id = req1.json()["id"]

    due_while_pending = client.get("/api/v1/dues?period=2026-12", headers=resident1_headers).json()[0]
    assert due_while_pending["remaining_kurus"] == 150000

    # 3. Yönetici onayı -> borç 100.000 kuruşa düşer, kasa +50.000 kuruş artar
    app1 = client.post(f"/api/v1/payment-requests/{req1_id}/approve", headers=admin_headers)
    assert app1.status_code == 200
    assert app1.json()["remaining_kurus"] == 100000
    assert app1.json()["due_status"] == "PARTIAL"

    # 4. Aynı bildirimi tekrar onaylama engeli (409)
    app1_dup = client.post(f"/api/v1/payment-requests/{req1_id}/approve", headers=admin_headers)
    assert app1_dup.status_code == 409

    # Kasa yalnız +50.000 artmış olmalı
    summary_after_partial = client.get("/api/v1/reports/summary", headers=admin_headers).json()
    assert summary_after_partial["net_cash_kurus"] == cash_before + 50000

    # 5. Ödeme reddetme senaryosu: borç ve kasa değişmez
    req2 = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "30000", "reference": "HATALI-REF"},
        headers=resident1_headers,
    )
    assert req2.status_code == 201
    req2_id = req2.json()["id"]

    rej = client.post(
        f"/api/v1/payment-requests/{req2_id}/reject",
        json={"reason": "Dekont tutarı banka hareketiyle uyuşmuyor."},
        headers=admin_headers,
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "REJECTED"

    summary_after_reject = client.get("/api/v1/reports/summary", headers=admin_headers).json()
    assert summary_after_reject["net_cash_kurus"] == cash_before + 50000

    # 6. Kalan 100.000 kuruşun tam ödenmesi (manuel ödeme + idempotency kontrolü)
    man1 = client.post(
        "/api/v1/payments/manual",
        json={
            "due_id": due_id,
            "amount_kurus": 100000,
            "paid_at": "2026-12-12",
            "idempotency_key": "manual-unique-key-100",
            "note": "Elden tahsilat",
        },
        headers=admin_headers,
    )
    assert man1.status_code == 201
    assert man1.json()["remaining_kurus"] == 0
    assert man1.json()["due_status"] == "PAID"

    # Aynı idempotency anahtarıyla tekrar gönderim engellenir
    man_dup = client.post(
        "/api/v1/payments/manual",
        json={
            "due_id": due_id,
            "amount_kurus": 100000,
            "paid_at": "2026-12-12",
            "idempotency_key": "manual-unique-key-100",
        },
        headers=admin_headers,
    )
    assert man_dup.status_code in (400, 409)


def test_concurrent_payment_approval_allows_only_one(
    client: TestClient,
    resident1_headers: dict[str, str],
) -> None:
    """Eş zamanlı iki onay isteğinden yalnızca biri başarılı olmalı; tek ödeme oluşmalı."""
    due_id = client.get("/api/v1/dues?period=2026-12", headers=resident1_headers).json()[0]["id"]
    req = client.post(
        "/api/v1/payment-requests",
        data={"due_id": str(due_id), "amount_kurus": "50000", "reference": "CONC-01"},
        headers=resident1_headers,
    )
    assert req.status_code == 201
    req_id = req.json()["id"]

    admin_actor = CurrentUser(
        id=1, ad_soyad="Yönetici Demo", email="admin@ornek.site", role="ADMIN", active=True, apartment_ids=()
    )

    def _try_approve() -> str:
        try:
            approve_payment_request(admin_actor, req_id)
            return "OK"
        except AppError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_try_approve)
        f2 = pool.submit(_try_approve)
        outcomes = [f1.result(), f2.result()]

    assert outcomes.count("OK") == 1
    assert outcomes.count("PAYMENT_REQUEST_ALREADY_REVIEWED") == 1

    with db_session() as conn:
        cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM payments WHERE request_id = ?", (req_id,)
        ).fetchone()["c"]
        assert cnt == 1


def test_transaction_rollback_leaves_no_partial_records(test_env: dict[str, Path]) -> None:
    """Atomik yazma işlemi ortasında hata oluşursa hiçbir kayıt kalmamalı."""
    with db_session() as conn:
        before_count = conn.execute("SELECT COUNT(*) FROM financial_transactions").fetchone()[0]
        with pytest.raises(RuntimeError):
            with write_transaction(conn):
                conn.execute(
                    """
                    INSERT INTO financial_transactions
                        (direction, category, amount_kurus, transaction_date, description, payment_id, created_by, created_at)
                    VALUES ('EXPENSE', 'RollbackTest', 9999, '2026-12-12', 'Yarım işlem', NULL, 1, '2026-12-12T10:00:00Z')
                    """
                )
                raise RuntimeError("Simüle edilmiş işlem hatası")

        after_count = conn.execute("SELECT COUNT(*) FROM financial_transactions").fetchone()[0]
        assert after_count == before_count


def test_idempotent_demo_seed_and_backup_restore(test_env: dict[str, Path]) -> None:
    db_path = test_env["db_path"]

    # Demo seed ikinci kez çalıştırıldığında sıfır yeni kayıt oluşturmalı
    stats = seed_demo_data(db_path)
    assert all(v == 0 for v in stats.values())

    # Yedekleme ve geri yükleme testi
    backup_file = test_env["backup_dir"] / "yedek_test.db"
    created_backup = backup_database(db_path, backup_file)
    assert created_backup.exists()
    assert created_backup.stat().st_size > 0

    # Canlı DB'ye yeni bir blok ekleyip sonra yedekten geri yükleyelim
    with db_session(db_path) as conn:
        with write_transaction(conn):
            conn.execute("INSERT INTO blocks (name, active) VALUES ('GeciciBlok', 1)")
        assert conn.execute("SELECT COUNT(*) FROM blocks WHERE name = 'GeciciBlok'").fetchone()[0] == 1

    restore_database(created_backup, db_path)

    with db_session(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM blocks WHERE name = 'GeciciBlok'").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM blocks").fetchone()[0] == 2
