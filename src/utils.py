"""Ortak sunucu yapılandırması, para/tarih, dosya güvenliği ve hata yardımcıları.

Finansal hesaplamalarda kesinlikle `float` kullanılmaz; tüm tutarlar
kuruş cinsinden tam sayı (`int`) veya `Decimal` ile işlenir.
"""

from __future__ import annotations

import logging
import os
import re
import secrets
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

# Proje kök dizini
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Sabitler
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_SIGNATURES: dict[str, tuple[bytes, str]] = {
    ".jpg": (b"\xff\xd8\xff", "image/jpeg"),
    ".png": (b"\x89PNG\r\n\x1a\n", "image/png"),
}

PERIOD_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
SAFE_KEY_RE = re.compile(r"^[A-Za-z0-9._/-]+$")


class AppError(Exception):
    """Uygulama iş kuralı ve güvenlik hataları için standart istisna."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message

    def to_detail(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class Settings:
    """Merkezi sunucu yapılandırma modeli."""

    app_env: str
    jwt_secret: str
    token_minutes: int
    db_path: Path
    private_files_dir: Path
    backup_dir: Path
    verify_base_url: str
    site_name: str
    site_timezone: str
    login_rate_limit_max_attempts: int
    login_rate_limit_window_seconds: int
    verify_rate_limit_max_requests: int
    verify_rate_limit_window_seconds: int
    cors_origins: tuple[str, ...]


_cached_settings: Settings | None = None


def _resolve_path(raw: str) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p
    return (PROJECT_ROOT / p).resolve()


def load_settings(force_reload: bool = False) -> Settings:
    """Ortam değişkenlerinden yapılandırmayı yükler."""
    global _cached_settings
    if _cached_settings is not None and not force_reload:
        return _cached_settings

    # Yalnızca mevcut ortam değişkenlerini ezmeden .env dosyasını yükle
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        load_dotenv(dotenv_path=env_file, override=False)

    app_env = os.getenv("APP_ENV", "development").strip().lower()
    jwt_secret = os.getenv("JWT_SECRET", "").strip()
    if not jwt_secret:
        if app_env == "production":
            raise RuntimeError(
                "Üretim ortamında JWT_SECRET ortam değişkeni zorunludur."
            )
        # Geliştirme/test ortamında süreç içi rastgele anahtar üret (kaynak kodda sabit gizli anahtar tutulmaz)
        jwt_secret = secrets.token_urlsafe(48)
        os.environ["JWT_SECRET"] = jwt_secret

    token_minutes = int(os.getenv("TOKEN_MINUTES", "60"))
    db_path = _resolve_path(os.getenv("DB_PATH", "runtime/site_yonetim.db"))
    private_files_dir = _resolve_path(
        os.getenv("PRIVATE_FILES_DIR", "runtime/private_files")
    )
    backup_dir = _resolve_path(os.getenv("BACKUP_DIR", "runtime/backups"))
    verify_base_url = os.getenv("VERIFY_BASE_URL", "http://192.168.1.100:8000").strip().rstrip("/")
    site_name = os.getenv("SITE_NAME", "Örnek Akademik Konut Sitesi").strip()
    site_timezone = os.getenv("SITE_TIMEZONE", "Europe/Istanbul").strip()

    login_max = int(os.getenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "10"))
    login_win = int(os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300"))
    verify_max = int(os.getenv("VERIFY_RATE_LIMIT_MAX_REQUESTS", "30"))
    verify_win = int(os.getenv("VERIFY_RATE_LIMIT_WINDOW_SECONDS", "60"))

    raw_cors = os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000")
    cors_origins = tuple(o.strip() for o in raw_cors.split(",") if o.strip())

    _cached_settings = Settings(
        app_env=app_env,
        jwt_secret=jwt_secret,
        token_minutes=token_minutes,
        db_path=db_path,
        private_files_dir=private_files_dir,
        backup_dir=backup_dir,
        verify_base_url=verify_base_url,
        site_name=site_name,
        site_timezone=site_timezone,
        login_rate_limit_max_attempts=login_max,
        login_rate_limit_window_seconds=login_win,
        verify_rate_limit_max_requests=verify_max,
        verify_rate_limit_window_seconds=verify_win,
        cors_origins=cors_origins,
    )
    return _cached_settings


def reset_settings_cache() -> None:
    """Testlerde yapılandırma önbelleğini sıfırlar."""
    global _cached_settings
    _cached_settings = None


# ---------------------------------------------------------------------------
# Para hesaplama yardımcıları (float YASAK)
# ---------------------------------------------------------------------------

def tl_to_kurus(value: str | int | Decimal) -> int:
    """TL tutarını kuruş tam sayısına çevirir. `float` kabul edilmez."""
    if isinstance(value, float):
        raise TypeError("Finansal hesaplamalarda float kullanılamaz; str, int veya Decimal kullanın.")
    try:
        dec = Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Geçersiz para tutarı.") from exc
    kurus = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(kurus)


def kurus_to_tl_str(kurus: int) -> str:
    """Kuruş tam sayısını Türkçe para biçimine çevirir (örn. 150050 -> '1.500,50 TL')."""
    if not isinstance(kurus, int) or isinstance(kurus, bool):
        raise TypeError("Kuruş değeri tam sayı olmalıdır.")
    sign = "-" if kurus < 0 else ""
    abs_val = abs(kurus)
    lira = abs_val // 100
    kr = abs_val % 100
    lira_formatted = f"{lira:,}".replace(",", ".")
    return f"{sign}{lira_formatted},{kr:02d} TL"


def calculate_collection_rate(collected_kurus: int, assessed_kurus: int) -> tuple[str | None, str]:
    """Tahsilat oranını Decimal ile hesaplar.

    Dönen değer: (sayısal string veya None, kullanıcı metni örn. '%85,50' veya 'N/A').
    """
    if assessed_kurus <= 0:
        return None, "N/A"
    rate = (
        Decimal(collected_kurus) * Decimal("100") / Decimal(assessed_kurus)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    tr_rate = f"%{str(rate).replace('.', ',')}"
    return str(rate), tr_rate


# ---------------------------------------------------------------------------
# Tarih ve saat yardımcıları
# ---------------------------------------------------------------------------

def utc_now_iso() -> str:
    """UTC zaman damgasını ISO 8601 formatında döndürür."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def site_today_iso(tz_name: str | None = None) -> str:
    """Site yerel zaman dilimine göre bugünün tarihini YYYY-MM-DD döndürür."""
    tz_label = tz_name or load_settings().site_timezone
    try:
        tz = ZoneInfo(tz_label)
    except ZoneInfoNotFoundError:
        # Europe/Istanbul sabit UTC+3 fallback
        tz = timezone(timedelta(hours=3))
    return datetime.now(tz).date().isoformat()


def validate_period(period: str) -> str:
    """YYYY-MM formatında dönem doğrulaması yapar."""
    cleaned = period.strip()
    if not PERIOD_RE.match(cleaned):
        raise AppError(400, "INVALID_PERIOD", "Dönem YYYY-MM biçiminde olmalıdır (örn. 2026-11).")
    return cleaned


def validate_iso_date(date_str: str) -> str:
    """YYYY-MM-DD formatında geçerli takvim tarihi doğrular."""
    cleaned = date_str.strip()
    try:
        parsed = date.fromisoformat(cleaned)
    except ValueError as exc:
        raise AppError(400, "INVALID_DATE", "Tarih YYYY-MM-DD biçiminde geçerli bir tarih olmalıdır.") from exc
    return parsed.isoformat()


def format_date_tr(iso_date: str) -> str:
    """YYYY-MM-DD tarihini DD.MM.YYYY biçimine çevirir."""
    try:
        d = date.fromisoformat(iso_date[:10])
        return d.strftime("%d.%m.%Y")
    except ValueError:
        return iso_date


# ---------------------------------------------------------------------------
# Güvenli dosya yardımcıları
# ---------------------------------------------------------------------------

def detect_allowed_image_type(content: bytes) -> tuple[str, str]:
    """Dosyanın ilk baytlarından (magic bytes) JPEG veya PNG olduğunu doğrular.

    Dönen değer: (uzantı, mime_type). Desteklenmiyorsa 415 AppError fırlatır.
    """
    for ext, (magic, mime) in ALLOWED_IMAGE_SIGNATURES.items():
        if content.startswith(magic):
            return ext, mime
    raise AppError(
        415,
        "UNSUPPORTED_FILE_TYPE",
        "Yalnızca geçerli JPEG veya PNG formatında dekont yüklenebilir.",
    )


def generate_file_key(subdir: str, ext: str) -> str:
    """Tahmin edilemeyen, yol geçişi içermeyen güvenli dosya anahtarı üretir."""
    safe_sub = re.sub(r"[^a-z0-9_-]", "", subdir.lower())
    safe_ext = ext if ext.startswith(".") else f".{ext}"
    return f"{safe_sub}/{secrets.token_hex(16)}{safe_ext}"


def safe_private_path(base_dir: Path, file_key: str) -> Path:
    """Özel dosya deposu içinde yol geçişini (path traversal) engelleyerek tam yolu çözer."""
    if not file_key or ".." in file_key or file_key.startswith(("/", "\\")) or ":" in file_key:
        raise AppError(400, "INVALID_FILE_KEY", "Geçersiz dosya anahtarı.")
    if not SAFE_KEY_RE.match(file_key):
        raise AppError(400, "INVALID_FILE_KEY", "Geçersiz dosya anahtarı karakteri.")

    base_resolved = base_dir.resolve()
    target = (base_resolved / file_key).resolve()
    try:
        target.relative_to(base_resolved)
    except ValueError as exc:
        raise AppError(400, "PATH_TRAVERSAL_BLOCKED", "Geçersiz dosya yolu.") from exc
    return target


# ---------------------------------------------------------------------------
# Güvenli loglama
# ---------------------------------------------------------------------------

def get_logger(name: str) -> logging.Logger:
    """Hassas veri sızdırmadan çalışan standart logger döndürür."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def sanitize_log_detail(detail: str, max_len: int = 200) -> str:
    """Audit log veya uygulama logları için güvenli, kısaltılmış metin üretir."""
    cleaned = re.sub(r"[\r\n\t]+", " ", detail).strip()
    return cleaned[:max_len]


def mask_token_for_log(token: str) -> str:
    """Doğrulama veya oturum token'ını loglara açık yazmamak için maskeler."""
    if not token:
        return "***"
    return "***REDACTED***"


def is_valid_verify_base_url(url: str) -> bool:
    """QR doğrulama URL'sinin geçerli http/https olduğunu kontrol eder."""
    return url.startswith("http://") or url.startswith("https://")


def build_verify_url(token: str, base_url: str | None = None) -> str:
    """QR kod içeriğine yazılacak merkezi doğrulama URL'sini oluşturur."""
    root = (base_url or load_settings().verify_base_url).strip().rstrip("/")
    return f"{root}/verify/receipts/{token}"


def safe_dict_summary(data: dict[str, Any]) -> str:
    """Audit log için yalnızca izinli anahtarları içeren kısa özet döndürür."""
    forbidden = {"password", "password_hash", "token", "jwt", "secret", "verification_token"}
    parts = [
        f"{k}={v}"
        for k, v in data.items()
        if k.lower() not in forbidden and v is not None
    ]
    return sanitize_log_detail("; ".join(parts))
