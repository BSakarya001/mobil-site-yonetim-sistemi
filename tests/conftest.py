"""Pytest ortak test fixture'ları.

Her test yalıtılmış geçici SQLite veritabanı ve geçici özel dosya dizini kullanır.
Çalışma veritabanı (runtime/) testler tarafından hiçbir zaman değiştirilmez.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import pytest
from fastapi.testclient import TestClient

from src.api import create_app
from src.db import seed_demo_data
from src.security import login_rate_limiter, verify_rate_limiter
from src.utils import reset_settings_cache

ADMIN_EMAIL = "admin@ornek.site"
ADMIN_PASS = "TestAdmin123!"
RESIDENT1_EMAIL = "sakin1@ornek.site"
RESIDENT2_EMAIL = "sakin2@ornek.site"
RESIDENT_PASS = "TestSakin123!"
AUDITOR_EMAIL = "denetci@ornek.site"
AUDITOR_PASS = "TestDenetci123!"


@pytest.fixture()
def test_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    """Geçici veritabanı, özel dosya dizini ve test ortam değişkenlerini hazırlar."""
    db_file = tmp_path / "test_site.db"
    private_dir = tmp_path / "private_files"
    backup_dir = tmp_path / "backups"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_SECRET", "test-only-super-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("TOKEN_MINUTES", "60")
    monkeypatch.setenv("DB_PATH", str(db_file))
    monkeypatch.setenv("PRIVATE_FILES_DIR", str(private_dir))
    monkeypatch.setenv("BACKUP_DIR", str(backup_dir))
    monkeypatch.setenv("VERIFY_BASE_URL", "http://192.168.1.50:8000")
    monkeypatch.setenv("SITE_NAME", "Örnek Çınar Öğrenci Konut Sitesi")
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", ADMIN_PASS)
    monkeypatch.setenv("DEMO_RESIDENT_PASSWORD", RESIDENT_PASS)
    monkeypatch.setenv("DEMO_AUDITOR_PASSWORD", AUDITOR_PASS)
    monkeypatch.setenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5")
    monkeypatch.setenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setenv("VERIFY_RATE_LIMIT_MAX_REQUESTS", "15")
    monkeypatch.setenv("VERIFY_RATE_LIMIT_WINDOW_SECONDS", "60")

    reset_settings_cache()
    login_rate_limiter.reset()
    verify_rate_limiter.reset()

    seed_demo_data(db_file)

    yield {
        "db_path": db_file,
        "private_dir": private_dir,
        "backup_dir": backup_dir,
    }

    reset_settings_cache()
    login_rate_limiter.reset()
    verify_rate_limiter.reset()


@pytest.fixture()
def client(test_env: dict[str, Path]) -> TestClient:
    app = create_app()
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def auth_header_factory(client: TestClient) -> Callable[[str, str], dict[str, str]]:
    def _login(email: str, password: str) -> dict[str, str]:
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert resp.status_code == 200, f"Login failed: {resp.text}"
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _login


@pytest.fixture()
def admin_headers(auth_header_factory: Callable[[str, str], dict[str, str]]) -> dict[str, str]:
    return auth_header_factory(ADMIN_EMAIL, ADMIN_PASS)


@pytest.fixture()
def resident1_headers(auth_header_factory: Callable[[str, str], dict[str, str]]) -> dict[str, str]:
    return auth_header_factory(RESIDENT1_EMAIL, RESIDENT_PASS)


@pytest.fixture()
def resident2_headers(auth_header_factory: Callable[[str, str], dict[str, str]]) -> dict[str, str]:
    return auth_header_factory(RESIDENT2_EMAIL, RESIDENT_PASS)


@pytest.fixture()
def auditor_headers(auth_header_factory: Callable[[str, str], dict[str, str]]) -> dict[str, str]:
    return auth_header_factory(AUDITOR_EMAIL, AUDITOR_PASS)
