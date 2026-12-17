"""Yöneticiye özel blok bazlı aidat analizi ve ayrıntılı borç takibi otomatik testleri.

İzole geçici SQLite test veritabanında çalışır; canlı/demo veritabanına dokunmaz.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_admin_analytics_role_authorization(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
    auditor_headers: dict[str, str],
) -> None:
    """Analiz uç noktasına yalnızca ADMIN erişebilir; diğer roller 401/403 alır."""
    r_unauth = client.get("/api/v1/admin/analytics/dues")
    assert r_unauth.status_code == 401

    r_res = client.get("/api/v1/admin/analytics/dues", headers=resident1_headers)
    assert r_res.status_code == 403

    r_aud = client.get("/api/v1/admin/analytics/dues", headers=auditor_headers)
    assert r_aud.status_code == 403

    r_adm = client.get("/api/v1/admin/analytics/dues", headers=admin_headers)
    assert r_adm.status_code == 200
    body = r_adm.json()
    assert body["block_expense_supported"] is False
    assert "site_summary" in body
    assert "blocks" in body
    assert "records" in body


def test_block_comparison_and_consistency_with_summary_and_dues(
    client: TestClient,
    admin_headers: dict[str, str],
    resident1_headers: dict[str, str],
) -> None:
    """Blok analizi rakamları mevcut /reports/summary ve /dues ile birebir tutarlı olmalıdır.

    Ayrıca yeni blok (C Blok), tam ödeme, kısmi ödeme ve hiç ödememe senaryoları doğrulanır.
    """
    # Yeni C Blok + 1 aktif daire ekle (yalnızca geçici test DB'sinde)
    c_block = client.post("/api/v1/blocks", json={"name": "C Blok"}, headers=admin_headers)
    assert c_block.status_code == 201
    c_block_id = c_block.json()["id"]

    c_apt = client.post(
        "/api/v1/apartments",
        json={"block_id": c_block_id, "number": "1", "floor": 1},
        headers=admin_headers,
    )
    assert c_apt.status_code == 201

    # 2027-03 için toplu aidat: 5 aktif daire × 1.500 TL = 7.500 TL
    batch = client.post(
        "/api/v1/dues/batch",
        json={"period": "2027-03", "due_date": "2027-03-25", "amount_kurus": 150000},
        headers=admin_headers,
    )
    assert batch.status_code == 201
    assert batch.json()["created_count"] == 5

    dues_2027 = client.get("/api/v1/dues?period=2027-03", headers=admin_headers).json()
    by_key = {(d["block_name"], d["apartment_number"]): d for d in dues_2027}

    # A Blok D.1 (Ayşe): 500 TL kısmi ödeme bildirimi -> onay öncesi analizde 0 TL tahsilat
    due_a1 = by_key[("A Blok", "1")]
    req_resp = client.post(
        "/api/v1/payment-requests",
        data={
            "due_id": str(due_a1["id"]),
            "amount_kurus": "50000",
            "reference": "EFT-ANALIZ-001",
        },
        headers=resident1_headers,
    )
    assert req_resp.status_code == 201
    req_id = req_resp.json()["id"]

    before_approve = client.get(
        "/api/v1/admin/analytics/dues?period=2027-03", headers=admin_headers
    ).json()
    assert before_approve["site_summary"]["collected_dues_kurus"] == 0

    # Yönetici bildirimi onaylar -> A Blok D.1 kısmi ödeme (500 TL ödenen, 1.000 TL kalan)
    app_resp = client.post(f"/api/v1/payment-requests/{req_id}/approve", headers=admin_headers)
    assert app_resp.status_code == 200

    # A Blok D.2 (Mehmet): manuel 1.500 TL tam ödeme
    due_a2 = by_key[("A Blok", "2")]
    man_resp = client.post(
        "/api/v1/payments/manual",
        json={
            "due_id": due_a2["id"],
            "amount_kurus": 150000,
            "paid_at": "2027-03-10",
            "idempotency_key": "analiz-manual-a2-full",
            "note": "Tam ödeme testi",
        },
        headers=admin_headers,
    )
    assert man_resp.status_code == 201

    # Analiz yanıtı ile /reports/summary birebir tutarlılık kontrolü
    analytics = client.get(
        "/api/v1/admin/analytics/dues?period=2027-03", headers=admin_headers
    ).json()
    summary = client.get("/api/v1/reports/summary?period=2027-03", headers=admin_headers).json()

    s = analytics["site_summary"]
    assert s["total_dues_kurus"] == summary["total_dues_kurus"] == 750000
    assert s["collected_dues_kurus"] == summary["collected_dues_kurus"] == 200000
    assert s["remaining_debt_kurus"] == summary["remaining_debt_kurus"] == 550000
    assert s["collection_rate_percent"] == summary["collection_rate_percent"] == "26.67"
    assert s["paid_apartments_count"] == 1
    assert s["partial_apartments_count"] == 1
    assert s["unpaid_apartments_count"] == 3
    assert s["billed_apartments_count"] == 5

    # 3 blok (A, B, C) yan yana doğru hesaplanmış olmalı
    blocks_by_name = {b["block_name"]: b for b in analytics["blocks"]}
    assert set(blocks_by_name.keys()) == {"A Blok", "B Blok", "C Blok"}

    a_blk = blocks_by_name["A Blok"]
    assert a_blk["total_dues_kurus"] == 300000
    assert a_blk["collected_kurus"] == 200000
    assert a_blk["remaining_kurus"] == 100000
    assert a_blk["collection_rate_percent"] == "66.67"
    assert a_blk["paid_apartments_count"] == 1
    assert a_blk["partial_apartments_count"] == 1
    assert a_blk["unpaid_apartments_count"] == 0

    b_blk = blocks_by_name["B Blok"]
    assert b_blk["total_dues_kurus"] == 300000
    assert b_blk["collected_kurus"] == 0
    assert b_blk["remaining_kurus"] == 300000
    assert b_blk["unpaid_apartments_count"] == 2

    c_blk = blocks_by_name["C Blok"]
    assert c_blk["total_dues_kurus"] == 150000
    assert c_blk["collected_kurus"] == 0
    assert c_blk["unpaid_apartments_count"] == 1

    # Blok toplamları site özetine tam eşit
    assert sum(b["total_dues_kurus"] for b in analytics["blocks"]) == s["total_dues_kurus"]
    assert sum(b["collected_kurus"] for b in analytics["blocks"]) == s["collected_dues_kurus"]
    assert sum(b["remaining_kurus"] for b in analytics["blocks"]) == s["remaining_debt_kurus"]

    # Bir bloğa tıklandığında (block_id filtresi) ayrıntılı liste filtrelenir ama tüm blok grafikleri korunur
    filtered_a = client.get(
        f"/api/v1/admin/analytics/dues?period=2027-03&block_id={a_blk['block_id']}",
        headers=admin_headers,
    ).json()
    assert len(filtered_a["blocks"]) == 3
    assert filtered_a["records_total"] == 2
    assert all(r["block_name"] == "A Blok" for r in filtered_a["records"])


def test_overdue_and_partial_payment_are_independent(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    """Vadesi geçmiş borca kısmi ödeme yapıldığında iki durum bağımsız gösterilmelidir."""
    # Demo seed'de 2026-11 borcunun vadesi 2026-11-10 (geçmiş tarih -> OVERDUE)
    dues_nov = client.get("/api/v1/dues?period=2026-11", headers=admin_headers).json()
    target_due = next(d for d in dues_nov if d["block_name"] == "A Blok" and d["apartment_number"] == "1")

    # 500 TL kısmi manuel ödeme
    p = client.post(
        "/api/v1/payments/manual",
        json={
            "due_id": target_due["id"],
            "amount_kurus": 50000,
            "paid_at": "2026-11-20",
            "idempotency_key": "analiz-overdue-partial-1",
            "note": "Gecikmiş kısmi ödeme",
        },
        headers=admin_headers,
    )
    assert p.status_code == 201

    resp = client.get(
        "/api/v1/admin/analytics/dues?period=2026-11", headers=admin_headers
    ).json()
    rec = next(r for r in resp["records"] if r["due_id"] == target_due["id"])

    assert rec["status"] == "OVERDUE"  # Mevcut kural korunur
    assert rec["payment_tier"] == "PARTIAL"  # Bağımsız kısmi ödeme katmanı!
    assert rec["is_overdue"] is True  # Bağımsız vade gecikmesi bayrağı!
    assert rec["paid_kurus"] == 50000
    assert rec["remaining_kurus"] == 100000

    # Kısmi ödeme filtresinde görünür
    only_partial = client.get(
        "/api/v1/admin/analytics/dues?period=2026-11&payment_tier=PARTIAL",
        headers=admin_headers,
    ).json()
    assert only_partial["records_total"] == 1
    assert only_partial["records"][0]["due_id"] == target_due["id"]

    # Vadesi geçmiş filtresinde de görünür (4 gecikmiş kayıttan biri)
    only_overdue = client.get(
        "/api/v1/admin/analytics/dues?period=2026-11&overdue_only=true",
        headers=admin_headers,
    ).json()
    assert only_overdue["records_total"] == 4
    assert any(r["due_id"] == target_due["id"] for r in only_overdue["records"])

    # Hiç ödemeyen filtresinde (NONE) görünmez
    only_none = client.get(
        "/api/v1/admin/analytics/dues?period=2026-11&payment_tier=NONE",
        headers=admin_headers,
    ).json()
    assert only_none["records_total"] == 3
    assert all(r["due_id"] != target_due["id"] for r in only_none["records"])

    # Kalan 1.000 TL ödenince artık tam ödendi ve gecikmiş değil
    p2 = client.post(
        "/api/v1/payments/manual",
        json={
            "due_id": target_due["id"],
            "amount_kurus": 100000,
            "paid_at": "2026-12-01",
            "idempotency_key": "analiz-overdue-partial-2",
            "note": "Kalan tahsilat",
        },
        headers=admin_headers,
    )
    assert p2.status_code == 201
    after_full = client.get(
        "/api/v1/admin/analytics/dues?period=2026-11&payment_tier=FULL",
        headers=admin_headers,
    ).json()
    assert after_full["records_total"] == 1
    assert after_full["records"][0]["is_overdue"] is False
    assert after_full["records"][0]["remaining_kurus"] == 0


def test_multiple_residents_and_multiple_payments_no_double_counting(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    """Aynı dairede 2 aktif sakin ve 2 kısmi ödeme varken borç/tahsilat çift sayılmamalıdır."""
    # Yeni kiracı hesabı açıp zaten Ayşe Demo (OWNER) bulunan A Blok D.1'e TENANT olarak ata
    u_resp = client.post(
        "/api/v1/users",
        json={
            "ad_soyad": "Zeynep Çokuzunsoyisimli Kiracı",
            "email": "kiraci_test@ornek.site",
            "password": "TestKiraci123!",
        },
        headers=admin_headers,
    )
    assert u_resp.status_code == 201
    tenant_id = u_resp.json()["id"]

    apts = client.get("/api/v1/apartments", headers=admin_headers).json()
    a1 = next(a for a in apts if a["block_name"] == "A Blok" and a["number"] == "1")
    rel = client.post(
        f"/api/v1/apartments/{a1['id']}/residents",
        json={"user_id": tenant_id, "relation_type": "TENANT", "start_date": "2026-06-01"},
        headers=admin_headers,
    )
    assert rel.status_code == 201

    dues_dec = client.get("/api/v1/dues?period=2026-12", headers=admin_headers).json()
    due_a1 = next(d for d in dues_dec if d["apartment_id"] == a1["id"])

    # Aynı borca 2 ayrı kısmi ödeme: 300 TL + 400 TL = 700 TL
    for idx, amt in enumerate((30000, 40000), start=1):
        mp = client.post(
            "/api/v1/payments/manual",
            json={
                "due_id": due_a1["id"],
                "amount_kurus": amt,
                "paid_at": "2026-12-10",
                "idempotency_key": f"double-count-check-{idx}",
            },
            headers=admin_headers,
        )
        assert mp.status_code == 201

    analytics = client.get(
        "/api/v1/admin/analytics/dues?period=2026-12", headers=admin_headers
    ).json()
    # 4 daire × 1.500 TL = 6.000 TL (asla 7.500 TL olmamalı!)
    assert analytics["site_summary"]["total_dues_kurus"] == 600000
    assert analytics["site_summary"]["collected_dues_kurus"] == 70000
    assert analytics["site_summary"]["remaining_debt_kurus"] == 530000
    assert analytics["site_summary"]["billed_apartments_count"] == 4

    rec_a1 = next(r for r in analytics["records"] if r["apartment_id"] == a1["id"])
    assert rec_a1["amount_kurus"] == 150000
    assert rec_a1["paid_kurus"] == 70000
    assert rec_a1["remaining_kurus"] == 80000
    assert "Ayşe Demo" in rec_a1["resident_names"]
    assert "Zeynep Çokuzunsoyisimli Kiracı" in rec_a1["resident_names"]
    assert len(rec_a1["resident_list"]) == 2


def test_search_pagination_empty_period_and_invalid_params(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    """Türkçe arama, sayfalama, boş dönem (0 bölme) ve geçersiz parametre doğrulaması."""
    # Türkçe büyük/küçük harf duyarsız arama ("AYŞE" -> Ayşe Demo)
    r_tr = client.get(
        "/api/v1/admin/analytics/dues?period=2026-12&search=AYŞE",
        headers=admin_headers,
    )
    assert r_tr.status_code == 200
    assert r_tr.json()["records_total"] == 1
    assert r_tr.json()["records"][0]["apartment_number"] == "1"

    # Daire numarasına göre arama ("2" -> A Blok D.2 ve B Blok D.2)
    r_apt = client.get(
        "/api/v1/admin/analytics/dues?period=2026-12&search=2",
        headers=admin_headers,
    )
    assert r_apt.status_code == 200
    assert r_apt.json()["records_total"] == 2

    # Sayfalama (limit & offset)
    p1 = client.get(
        "/api/v1/admin/analytics/dues?period=2026-12&limit=2&offset=0",
        headers=admin_headers,
    ).json()
    p2 = client.get(
        "/api/v1/admin/analytics/dues?period=2026-12&limit=2&offset=2",
        headers=admin_headers,
    ).json()
    assert p1["records_total"] == 4
    assert len(p1["records"]) == 2
    assert len(p2["records"]) == 2
    ids1 = {r["due_id"] for r in p1["records"]}
    ids2 = {r["due_id"] for r in p2["records"]}
    assert ids1.isdisjoint(ids2)

    # Boş dönem -> 0 bölme hatası olmamalı, N/A dönmeli, bloklar yine listelenmeli
    r_empty = client.get(
        "/api/v1/admin/analytics/dues?period=2030-01",
        headers=admin_headers,
    )
    assert r_empty.status_code == 200
    empty_body = r_empty.json()
    assert empty_body["records_total"] == 0
    assert empty_body["records"] == []
    assert empty_body["site_summary"]["total_dues_kurus"] == 0
    assert empty_body["site_summary"]["collection_rate_display"] == "N/A"
    assert len(empty_body["blocks"]) == 2

    # Geçersiz dönem / durum -> 400
    assert client.get(
        "/api/v1/admin/analytics/dues?period=2026-99", headers=admin_headers
    ).status_code == 400
    assert client.get(
        "/api/v1/admin/analytics/dues?status=INVALID_X", headers=admin_headers
    ).status_code == 400
    assert client.get(
        "/api/v1/admin/analytics/dues?payment_tier=UNKNOWN", headers=admin_headers
    ).status_code == 400


def test_mobile_api_client_network_error_never_falls_back_to_demo() -> None:
    """Canlı modda ağ hatası oluştuğunda istemci kesinlikle DEMO verisine geçmez."""
    import pytest

    from mobile.site_ui.api_client import ApiError, SiteApiClient

    api = SiteApiClient(
        base_url="http://127.0.0.1:1/api/v1",
        demo_mode=False,
        timeout_seconds=1.0,
    )
    api._token = "fake-live-token"

    with pytest.raises(ApiError) as exc_info:
        api.get_admin_dues_analytics()

    assert exc_info.value.is_network_error is True
    assert api.demo_mode is False


def test_odemeler_screen_role_visibility_and_analytics_error_isolation() -> None:
    """Analiz sekmesi yalnızca ADMIN'e görünür; analiz API hatası mevcut ödemeleri bozmaz."""
    from mobile.site_ui.api_client import ApiError
    from mobile.site_ui.screens.odemeler import build_odemeler_screen

    def _collect_texts(ctrl) -> list[str]:
        found: list[str] = []
        if hasattr(ctrl, "value") and isinstance(ctrl.value, str):
            found.append(ctrl.value)
        if hasattr(ctrl, "content") and ctrl.content is not None:
            if isinstance(ctrl.content, str):
                found.append(ctrl.content)
            else:
                found.extend(_collect_texts(ctrl.content))
        if hasattr(ctrl, "controls") and ctrl.controls:
            for ch in ctrl.controls:
                found.extend(_collect_texts(ch))
        return found

    class _DummyPage:
        def __init__(self) -> None:
            self.services: list = []

        def update(self) -> None:
            pass

        def show_dialog(self, _dlg) -> None:
            pass

        def pop_dialog(self) -> None:
            pass

    class _StubApi:
        def __init__(self, role: str, *, fail_analytics: bool = False) -> None:
            self.demo_mode = False
            self.current_user = {"id": 1, "ad_soyad": "Test", "role": role}
            self.fail_analytics = fail_analytics
            self.analytics_called = False

        def list_payments(self):
            return [
                {
                    "id": 1,
                    "due_id": 1,
                    "apartment_id": 1,
                    "block_name": "A Blok",
                    "apartment_number": "1",
                    "period": "2026-12",
                    "amount_kurus": 50000,
                    "paid_at": "2026-12-15T10:00:00Z",
                    "receipt_id": 1,
                    "receipt_no": "MKB-2026-000001",
                }
            ]

        def list_dues(self):
            return [
                {
                    "id": 1,
                    "apartment_id": 1,
                    "block_name": "A Blok",
                    "apartment_number": "1",
                    "period": "2026-12",
                    "due_date": "2026-12-25",
                    "amount_kurus": 150000,
                    "paid_kurus": 50000,
                    "remaining_kurus": 100000,
                    "status": "PARTIAL",
                }
            ]

        def list_payment_requests(self):
            return []

        def get_admin_dues_analytics(self, **_kwargs):
            self.analytics_called = True
            if self.fail_analytics:
                raise ApiError(500, "INTERNAL_ERROR", "Analiz servisi geçici olarak erişilemez.")
            return {
                "period": None,
                "selected_block_id": None,
                "available_periods": ["2026-12"],
                "block_expense_supported": False,
                "site_summary": {
                    "total_dues_kurus": 150000,
                    "collected_dues_kurus": 50000,
                    "remaining_debt_kurus": 100000,
                    "collection_rate_percent": "33.33",
                    "collection_rate_display": "%33,33",
                    "total_blocks_count": 1,
                    "billed_apartments_count": 1,
                    "paid_apartments_count": 0,
                    "partial_apartments_count": 1,
                    "unpaid_apartments_count": 0,
                    "overdue_apartments_count": 0,
                    "dues_record_count": 1,
                },
                "blocks": [],
                "records_total": 0,
                "limit": 50,
                "offset": 0,
                "records": [],
            }

    class _DummyApp:
        def __init__(self, api: _StubApi) -> None:
            self.api = api
            self.page = _DummyPage()

        def register_service(self, srv) -> None:
            self.page.services.append(srv)

    # 1. ADMIN: Analiz API hata verse bile varsayılan "İşlemler & Makbuz" ekranı sorunsuz açılır
    admin_api = _StubApi("ADMIN", fail_analytics=True)
    admin_body = build_odemeler_screen(_DummyApp(admin_api))
    admin_texts = " | ".join(_collect_texts(admin_body))
    assert admin_api.analytics_called is True
    assert "İşlemler & Makbuz" in admin_texts
    assert "Blok Analizi & Borç" in admin_texts
    assert "Doğrudan Manuel Tahsilat" in admin_texts
    assert "Onaylı Tahsilatlar ve Makbuzlar" in admin_texts

    # 2. RESIDENT: Analiz API hiç çağrılmaz ve analiz sekmesi görünmez
    res_api = _StubApi("RESIDENT")
    res_body = build_odemeler_screen(_DummyApp(res_api))
    res_texts = " | ".join(_collect_texts(res_body))
    assert res_api.analytics_called is False
    assert "Blok Analizi & Borç" not in res_texts
    assert "Yeni Ödeme Bildirimi" in res_texts

    # 3. AUDITOR: Analiz API hiç çağrılmaz ve analiz sekmesi görünmez
    aud_api = _StubApi("AUDITOR")
    aud_body = build_odemeler_screen(_DummyApp(aud_api))
    aud_texts = " | ".join(_collect_texts(aud_body))
    assert aud_api.analytics_called is False
    assert "Blok Analizi & Borç" not in aud_texts
    assert "Salt okunur tahsilat listesi" in aud_texts

