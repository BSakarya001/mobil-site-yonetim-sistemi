"""Arıza/talep ve duyuru (src/api_iletisim.py) yetki ve iş kuralı testleri (Geliştirici B).

Bu test dosyası hem:
1. Geliştirici B'nin `feat/devB-mobile` dalında tek başına (geçici SQLite şemasıyla),
2. Hem de Geliştirici A'nın `src/api.py`, `src/db.py`, `src/security.py` dosyalarıyla
   tam birleştirilmiş ortamda (gerçek JWT ve merkezi FastAPI uygulaması üzerinden)
otomatik olarak çalışacak biçimde tasarlanmıştır.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pytest
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from src import api_iletisim

STANDALONE_SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_soyad TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('ADMIN', 'RESIDENT', 'AUDITOR')),
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);
CREATE TABLE blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE apartments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    block_id INTEGER NOT NULL REFERENCES blocks(id),
    number TEXT NOT NULL,
    floor INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    apartment_id INTEGER NOT NULL REFERENCES apartments(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')),
    admin_note TEXT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_by INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL
);
CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER NULL REFERENCES users(id),
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id INTEGER NULL,
    detail TEXT NULL,
    created_at TEXT NOT NULL
);
"""


def _build_standalone_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[TestClient, dict[str, dict[str, str]]]:
    """`feat/devB-mobile` dalında backend birleştirilmeden önce bağımsız test ortamı kurar."""
    db_file = tmp_path / "iletisim_standalone.db"
    conn = sqlite3.connect(str(db_file))
    conn.executescript(STANDALONE_SCHEMA)
    now = "2026-12-13T12:00:00Z"
    conn.execute(
        "INSERT INTO users (id, ad_soyad, email, password_hash, role, active, created_at) VALUES "
        "(1, 'Yönetici Demo', 'admin@ornek.site', 'h', 'ADMIN', 1, ?),"
        "(2, 'Ayşe Demo', 'sakin1@ornek.site', 'h', 'RESIDENT', 1, ?),"
        "(3, 'Mehmet Demo', 'sakin2@ornek.site', 'h', 'RESIDENT', 1, ?),"
        "(4, 'Denetçi Demo', 'denetci@ornek.site', 'h', 'AUDITOR', 1, ?)",
        (now, now, now, now),
    )
    conn.execute("INSERT INTO blocks (id, name, active) VALUES (1, 'A Blok', 1)")
    conn.execute(
        "INSERT INTO apartments (id, block_id, number, floor, active) VALUES "
        "(1, 1, '1', 1, 1), (2, 1, '2', 1, 1)"
    )
    conn.execute(
        "INSERT INTO announcements (title, content, created_by, created_at) VALUES (?, ?, 1, ?)",
        ("Başlangıç Duyurusu", "Yapay demo duyurusu.", now),
    )
    conn.commit()
    conn.close()

    @contextmanager
    def _test_db_session(_db_path=None) -> Iterator[sqlite3.Connection]:
        c = sqlite3.connect(str(db_file), isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON;")
        try:
            yield c
        finally:
            c.close()

    monkeypatch.setattr(api_iletisim, "db_session", _test_db_session)

    users_map = {
        "admin-token": api_iletisim.CurrentUser(1, "Yönetici Demo", "admin@ornek.site", "ADMIN", True, ()),
        "resident1-token": api_iletisim.CurrentUser(2, "Ayşe Demo", "sakin1@ornek.site", "RESIDENT", True, (1,)),
        "resident2-token": api_iletisim.CurrentUser(3, "Mehmet Demo", "sakin2@ornek.site", "RESIDENT", True, (2,)),
        "auditor-token": api_iletisim.CurrentUser(4, "Denetçi Demo", "denetci@ornek.site", "AUDITOR", True, ()),
    }

    def _override_user(authorization: str | None = Header(default=None)) -> api_iletisim.CurrentUser:
        if not authorization or not authorization.startswith("Bearer "):
            raise api_iletisim.AppError(401, "AUTH_REQUIRED", "Oturum gerekli.")
        token = authorization.removeprefix("Bearer ").strip()
        if token not in users_map:
            raise api_iletisim.AppError(401, "INVALID_TOKEN", "Geçersiz belirteç.")
        return users_map[token]

    app = FastAPI()

    @app.exception_handler(api_iletisim.AppError)
    async def _err(_req: Request, exc: api_iletisim.AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.to_detail()})

    app.include_router(api_iletisim.router, prefix="/api/v1")
    app.dependency_overrides[api_iletisim._fallback_current_user] = _override_user  # type: ignore[attr-defined]

    headers = {
        "admin": {"Authorization": "Bearer admin-token"},
        "resident1": {"Authorization": "Bearer resident1-token"},
        "resident2": {"Authorization": "Bearer resident2-token"},
        "auditor": {"Authorization": "Bearer auditor-token"},
    }
    return TestClient(app), headers


@pytest.fixture()
def iletisim_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Birleştirilmiş backend varsa gerçek FastAPI+JWT, yoksa bağımsız SQLite harness kullanır."""
    if api_iletisim._USING_BACKEND_INTEGRATION:
        from src.api import create_app
        from src.db import seed_demo_data
        from src.security import login_rate_limiter, verify_rate_limiter
        from src.utils import reset_settings_cache

        db_file = tmp_path / "iletisim_integrated.db"
        monkeypatch.setenv("APP_ENV", "test")
        monkeypatch.setenv("JWT_SECRET", "iletisim-test-secret-key-at-least-32-chars-long")
        monkeypatch.setenv("DB_PATH", str(db_file))
        monkeypatch.setenv("PRIVATE_FILES_DIR", str(tmp_path / "private"))
        monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "backups"))
        monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "TestAdmin123!")
        monkeypatch.setenv("DEMO_RESIDENT_PASSWORD", "TestSakin123!")
        monkeypatch.setenv("DEMO_AUDITOR_PASSWORD", "TestDenetci123!")

        reset_settings_cache()
        login_rate_limiter.reset()
        verify_rate_limiter.reset()
        seed_demo_data(db_file)

        app = create_app()
        with TestClient(app) as tc:
            def _hdr(email: str, pw: str) -> dict[str, str]:
                r = tc.post("/api/v1/auth/login", json={"email": email, "password": pw})
                assert r.status_code == 200, r.text
                return {"Authorization": f"Bearer {r.json()['access_token']}"}

            headers = {
                "admin": _hdr("admin@ornek.site", "TestAdmin123!"),
                "resident1": _hdr("sakin1@ornek.site", "TestSakin123!"),
                "resident2": _hdr("sakin2@ornek.site", "TestSakin123!"),
                "auditor": _hdr("denetci@ornek.site", "TestDenetci123!"),
            }
            yield tc, headers

        reset_settings_cache()
        login_rate_limiter.reset()
        verify_rate_limiter.reset()
    else:
        tc, headers = _build_standalone_client(tmp_path, monkeypatch)
        with tc:
            yield tc, headers


def test_sakin_talep_olusturur_ve_sadece_kendi_talebini_gorur(iletisim_env) -> None:
    client, h = iletisim_env

    # Sakin 1 kendi dairesi için talep açar
    r1 = client.post(
        "/api/v1/tickets",
        headers=h["resident1"],
        json={
            "category": "Asansör",
            "title": "A Blok asansör kapısı arızalı",
            "description": "3. katta kapı kapanırken takılıyor.",
        },
    )
    assert r1.status_code == 201, r1.text
    t1 = r1.json()
    assert t1["status"] == "OPEN"
    assert t1["apartment_id"] == 1
    assert t1["block_name"] == "A Blok"

    # Sakin 2 kendi dairesi için talep açar
    r2 = client.post(
        "/api/v1/tickets",
        headers=h["resident2"],
        json={
            "category": "Su Tesisatı",
            "title": "Koridor sensörlü lamba yanmıyor",
            "description": "Giriş katı lambası arızalı.",
        },
    )
    assert r2.status_code == 201, r2.text
    t2 = r2.json()
    assert t2["apartment_id"] == 2

    # Sakin 1 sadece kendi talebini görür
    list_r1 = client.get("/api/v1/tickets", headers=h["resident1"])
    assert list_r1.status_code == 200
    ids_r1 = [item["id"] for item in list_r1.json()]
    assert ids_r1 == [t1["id"]]

    # Yönetici tüm talepleri görür
    list_admin = client.get("/api/v1/tickets", headers=h["admin"])
    assert list_admin.status_code == 200
    ids_admin = {item["id"] for item in list_admin.json()}
    assert {t1["id"], t2["id"]}.issubset(ids_admin)


def test_sakin_baska_daireye_talep_acamaz_ve_yetki_sinirlari(iletisim_env) -> None:
    client, h = iletisim_env

    # Sakin 1, Sakin 2'nin dairesine (id=2) talep açamaz -> 404
    r_other = client.post(
        "/api/v1/tickets",
        headers=h["resident1"],
        json={
            "apartment_id": 2,
            "category": "Elektrik",
            "title": "Yetkisiz daire denemesi",
            "description": "Başka daire adına kayıt denemesi.",
        },
    )
    assert r_other.status_code == 404

    # Yönetici ve Denetçi talep oluşturamaz -> 403
    for role_key in ("admin", "auditor"):
        resp = client.post(
            "/api/v1/tickets",
            headers=h[role_key],
            json={
                "category": "Genel",
                "title": "Yetkisiz rol",
                "description": "Yalnız sakin talep açabilir.",
            },
        )
        assert resp.status_code == 403

    # Denetçi talepleri okuyamaz -> 403 (yetki matrisine göre)
    r_auditor = client.get("/api/v1/tickets", headers=h["auditor"])
    assert r_auditor.status_code == 403


def test_yonetici_talep_durumunu_gunceller_ve_gecersiz_durum_reddedilir(iletisim_env) -> None:
    client, h = iletisim_env

    created = client.post(
        "/api/v1/tickets",
        headers=h["resident1"],
        json={
            "category": "Aydınlatma",
            "title": "Bahçe lambası sönük",
            "description": "Giriş kapısı önündeki lamba çalışmıyor.",
        },
    ).json()
    tid = created["id"]

    # Sakin talep durumunu güncelleyemez -> 403
    r_forbid = client.patch(
        f"/api/v1/tickets/{tid}",
        headers=h["resident1"],
        json={"status": "RESOLVED"},
    )
    assert r_forbid.status_code == 403

    # Geçersiz durum reddedilir -> 422
    r_invalid = client.patch(
        f"/api/v1/tickets/{tid}",
        headers=h["admin"],
        json={"status": "INVALID_STATE"},
    )
    assert r_invalid.status_code == 422

    # Boş güncelleme reddedilir -> 400
    r_empty = client.patch(f"/api/v1/tickets/{tid}", headers=h["admin"], json={})
    assert r_empty.status_code == 400

    # Yönetici durumu ve notu günceller -> 200
    r_ok = client.patch(
        f"/api/v1/tickets/{tid}",
        headers=h["admin"],
        json={"status": "RESOLVED", "admin_note": "Elektrikçi çağrıldı ve ampul değiştirildi."},
    )
    assert r_ok.status_code == 200, r_ok.text
    updated = r_ok.json()
    assert updated["status"] == "RESOLVED"
    assert updated["admin_note"] == "Elektrikçi çağrıldı ve ampul değiştirildi."

    # Filtre testi: RESOLVED listesinde yer almalı, geçersiz filtre 400 dönmeli
    r_filtered = client.get("/api/v1/tickets?status=RESOLVED", headers=h["admin"])
    assert r_filtered.status_code == 200
    assert any(item["id"] == tid for item in r_filtered.json())

    r_bad_filter = client.get("/api/v1/tickets?status=UNKNOWN", headers=h["admin"])
    assert r_bad_filter.status_code == 400

    # Olmayan talep -> 404
    r_missing = client.patch(
        "/api/v1/tickets/999999",
        headers=h["admin"],
        json={"status": "CLOSED"},
    )
    assert r_missing.status_code == 404


def test_duyuru_yayinlama_ve_tum_rollerin_okumasi(iletisim_env) -> None:
    client, h = iletisim_env

    # Sakin ve Denetçi duyuru yayınlayamaz -> 403
    for role_key in ("resident1", "auditor"):
        r_no = client.post(
            "/api/v1/announcements",
            headers=h[role_key],
            json={"title": "Yetkisiz Duyuru", "content": "Bu istek reddedilmeli."},
        )
        assert r_no.status_code == 403

    # Yönetici duyuru yayınlar -> 201
    r_pub = client.post(
        "/api/v1/announcements",
        headers=h["admin"],
        json={
            "title": "Aralık Ayı Bakım Planı",
            "content": "Cumartesi saat 10:00'da su deposu temizliği yapılacaktır.",
        },
    )
    assert r_pub.status_code == 201, r_pub.text
    ann = r_pub.json()
    assert ann["title"] == "Aralık Ayı Bakım Planı"

    # Üç rol de (ADMIN, RESIDENT, AUDITOR) duyuruyu okuyabilir -> 200
    for role_key in ("admin", "resident1", "auditor"):
        r_list = client.get("/api/v1/announcements", headers=h[role_key])
        assert r_list.status_code == 200
        titles = [item["title"] for item in r_list.json()]
        assert "Aralık Ayı Bakım Planı" in titles

    # Oturumsuz erişim -> 401
    assert client.get("/api/v1/announcements").status_code == 401
    assert client.get("/api/v1/tickets").status_code == 401
