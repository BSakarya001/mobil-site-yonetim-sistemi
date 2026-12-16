"""Mobil istemci kalıcı API sunucu adresi, güvenlik/gizlilik ve ana panel grafik testleri.

Tüm testler `tmp_path` üzerinde izole `FLET_APP_STORAGE_DATA` dizini kullanır;
kullanıcının gerçek ayar dosyasına veya çalışma veritabanına dokunulmaz.
"""

from __future__ import annotations

import json
from pathlib import Path

import flet as ft
import pytest

from mobile.site_ui import components, utils
from mobile.site_ui.api_client import SiteApiClient


def test_save_and_reload_api_url_persists_across_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kullanıcı sunucu adresini kaydettiğinde uygulama yeniden açılışında korunmalıdır."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))

    assert utils.load_saved_api_url() is None

    saved_ok, normalized = utils.save_api_url("192.168.1.77:8000")
    assert saved_ok is True
    assert normalized == "http://192.168.1.77:8000/api/v1"

    # Yeniden başlatma simülasyonu: yeni yükleme kayıtlı adresi döndürmeli
    reloaded = utils.load_saved_api_url()
    assert reloaded == "http://192.168.1.77:8000/api/v1"

    # Yeni SiteApiClient bu adresle başlatılabilmeli
    client = SiteApiClient(base_url=reloaded, demo_mode=False)
    assert client.base_url == "http://192.168.1.77:8000/api/v1"


def test_logout_clears_session_but_preserves_saved_api_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Çıkış yapıldığında oturum/token temizlenmeli, kayıtlı sunucu adresi korunmalıdır."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))

    saved_ok, normalized = utils.save_api_url("https://site.ornek.edu.tr")
    assert saved_ok is True
    assert normalized == "https://site.ornek.edu.tr/api/v1"

    client = SiteApiClient(base_url=normalized, demo_mode=True)
    client.login("admin@ornek.site", "GeciciDemoParola123!")
    assert client.is_authenticated is True
    assert client.current_user is not None

    client.logout()
    assert client.is_authenticated is False
    assert client.current_user is None
    assert client.base_url == "https://site.ornek.edu.tr/api/v1"
    assert utils.load_saved_api_url() == "https://site.ornek.edu.tr/api/v1"


def test_invalid_or_empty_urls_rejected_without_corrupting_saved_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Geçersiz ve boş URL'ler reddedilmeli, önceden kayıtlı adres bozulmamalıdır."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))

    ok, initial = utils.save_api_url("http://10.0.0.15:8000/api/v1")
    assert ok is True

    for invalid_url in [
        "",
        "   ",
        "http://gecersiz adres:8000",
        "ftp://10.0.0.15:8000",
        "javascript:alert(1)",
        "http://:8000",
        "http://10.0.0.15:999999",
    ]:
        with pytest.raises(ValueError):
            utils.save_api_url(invalid_url)

    # Önceden kaydedilen geçerli adres değişmeden korunmalı
    assert utils.load_saved_api_url() == initial


def test_storage_failure_does_not_crash_and_reports_false(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Depolama dizini yazılamadığında uygulama çökmemeli ve (False, normalized) döndürmelidir."""
    blocker_file = tmp_path / "not_a_directory"
    blocker_file.write_text("engel", encoding="utf-8")
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(blocker_file))

    saved_ok, normalized = utils.save_api_url("http://192.168.10.20:8000")
    assert saved_ok is False
    assert normalized == "http://192.168.10.20:8000/api/v1"
    assert utils.load_saved_api_url() is None


def test_connection_probe_does_not_modify_saved_server_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bağlantıyı Test Et geçici istemci kullanır; kayıtlı sunucu adresini tek başına değiştirmez."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))

    ok, original = utils.save_api_url("http://192.168.1.40:8000/api/v1")
    assert ok is True

    # Geçici test istemcisi farklı bir adresi doğrular (giris.py _test_conn davranışı)
    probe_url = utils.validate_and_normalize_api_url("http://192.168.1.99:8000")
    probe_client = SiteApiClient(base_url=probe_url, demo_mode=True)
    assert probe_client.health()["status"] == "ok"

    # Kayıtlı adres değişmemiş olmalı
    assert utils.load_saved_api_url() == original


def test_persistent_storage_contains_only_api_base_url_no_secrets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Diske yalnızca `api_base_url` yazılmalı; JWT token, parola veya kullanıcı bilgisi bulunmamalıdır."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))

    saved_ok, normalized = utils.save_api_url("http://192.168.1.55:8000")
    assert saved_ok is True

    client = SiteApiClient(base_url=normalized, demo_mode=True)
    client.login("sakin1@ornek.site", "GizliTestParolasi123!")

    settings_file = tmp_path / "client_settings.json"
    assert settings_file.exists()
    raw_text = settings_file.read_text(encoding="utf-8")
    parsed = json.loads(raw_text)

    assert set(parsed.keys()) == {"api_base_url"}
    for forbidden in ("token", "password", "parola", "sakin1@ornek.site", "GizliTestParolasi123!", "demo-token"):
        assert forbidden not in raw_text.lower()


def test_hero_chart_card_vertical_layout_for_small_screens() -> None:
    """1–2 aylık finansal grafik küçük ekranlarda (320–360 dp) tutar kesilmemesi için dikey Column kullanmalıdır."""
    two_months = [
        {"month": "2026-11", "income_kurus": 1000000, "expense_kurus": 305000, "net_kurus": 695000},
        {"month": "2026-12", "income_kurus": 150000, "expense_kurus": 45000, "net_kurus": 105000},
    ]
    card = components.hero_chart_card(
        eyebrow="Net Kasa Bakiyesi",
        main_value="8.000,00 TL",
        inline_caption="2 ay",
        monthly_items=two_months,
        fallback_income_kurus=1150000,
        fallback_expense_kurus=350000,
    )
    assert isinstance(card, ft.Container)
    assert isinstance(card.content, ft.Column)
    chart_area = card.content.controls[2]
    # 1-2 ay kartları yan yana Row yerine alt alta Column olarak yerleşmeli
    assert isinstance(chart_area, ft.Column)
    assert len(chart_area.controls) == 2

    # 0 ay ve 4 ay durumları da hatasız oluşmalı
    card_zero = components.hero_chart_card(
        eyebrow="Net Kasa",
        main_value="0,00 TL",
        inline_caption="Kayıt yok",
        monthly_items=[],
    )
    assert card_zero is not None

    four_months = [
        {"month": f"2026-0{m}", "income_kurus": 500000, "expense_kurus": 200000, "net_kurus": 300000}
        for m in (6, 7, 8, 9)
    ]
    card_four = components.hero_chart_card(
        eyebrow="Net Kasa",
        main_value="12.000,00 TL",
        inline_caption="4 ay",
        monthly_items=four_months,
        fallback_income_kurus=2000000,
        fallback_expense_kurus=800000,
    )
    assert card_four is not None
