"""Kimlik doğrulama, Argon2 parola özetleme, JWT yönetimi, yetkilendirme ve hız sınırlama.

Bu modüldeki `get_current_user`, `require_roles`, `CurrentUser` ve `ensure_apartment_access`
yardımcıları Geliştirici B'nin `src/api_iletisim.py` modülü ile ortak kullanılır.
"""

from __future__ import annotations

import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from src.db import db_session
from src.utils import AppError, load_settings

JWT_ALGORITHM = "HS256"
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_password_hasher = PasswordHash.recommended()
_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    """Doğrulanmış oturum kullanıcısının veritabanından okunan güncel durumu."""

    id: int
    ad_soyad: str
    email: str
    role: str
    active: bool
    apartment_ids: tuple[int, ...]


# ---------------------------------------------------------------------------
# Parola özetleme ve doğrulama (Argon2)
# ---------------------------------------------------------------------------

def validate_password_policy(password: str) -> None:
    """Minimum ve maksimum parola uzunluğu politikasını doğrular."""
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise AppError(
            400,
            "WEAK_PASSWORD",
            f"Parola en az {MIN_PASSWORD_LENGTH} karakter olmalıdır.",
        )
    if len(password) > MAX_PASSWORD_LENGTH:
        raise AppError(
            400,
            "PASSWORD_TOO_LONG",
            f"Parola en fazla {MAX_PASSWORD_LENGTH} karakter olabilir.",
        )


def hash_password(password: str) -> str:
    """Parolayı Argon2 ile güvenli biçimde özetler."""
    validate_password_policy(password)
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Düz parolayı Argon2 özetiyle sabit zamanlı doğrular."""
    if not plain_password or len(plain_password) > MAX_PASSWORD_LENGTH:
        return False
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# JWT üretimi ve doğrulama (HS256 sabit algoritma)
# ---------------------------------------------------------------------------

def create_access_token(user_id: int, expires_minutes: int | None = None) -> tuple[str, int]:
    """İmzalı HS256 JWT üretir. Token içinde kişisel/finansal bilgi bulunmaz."""
    settings = load_settings()
    ttl_minutes = expires_minutes if expires_minutes is not None else settings.token_minutes
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=ttl_minutes)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": secrets.token_hex(12),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)
    return token, ttl_minutes * 60


def decode_access_token(token: str) -> int:
    """JWT imzasını, sabit algoritmasını ve süresini doğrular; kullanıcı ID'sini döndürür."""
    settings = load_settings()
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != JWT_ALGORITHM:
            raise AppError(401, "INVALID_TOKEN", "Geçersiz erişim belirteci.")
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat"]},
        )
        sub = payload.get("sub")
        if sub is None:
            raise AppError(401, "INVALID_TOKEN", "Geçersiz erişim belirteci.")
        return int(sub)
    except AppError:
        raise
    except jwt.ExpiredSignatureError as exc:
        raise AppError(401, "TOKEN_EXPIRED", "Oturum süresi dolmuştur. Lütfen tekrar giriş yapın.") from exc
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise AppError(401, "INVALID_TOKEN", "Geçersiz erişim belirteci.") from exc


# ---------------------------------------------------------------------------
# Kaynak yükleme ve FastAPI yetki bağımlılıkları
# ---------------------------------------------------------------------------

def load_active_user_by_id(conn: sqlite3.Connection, user_id: int) -> CurrentUser:
    """Kullanıcının güncel rolünü, aktiflik durumunu ve aktif dairelerini DB'den yükler."""
    row = conn.execute(
        "SELECT id, ad_soyad, email, role, active FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if not row:
        raise AppError(401, "INVALID_TOKEN", "Geçersiz erişim belirteci.")
    if int(row["active"]) != 1:
        raise AppError(401, "INACTIVE_USER", "Hesabınız pasif durumdadır.")

    apt_rows = conn.execute(
        """
        SELECT DISTINCT apartment_id
        FROM apartment_residents
        WHERE user_id = ? AND end_date IS NULL
        ORDER BY apartment_id ASC
        """,
        (user_id,),
    ).fetchall()
    apt_ids = tuple(int(r["apartment_id"]) for r in apt_rows)

    return CurrentUser(
        id=int(row["id"]),
        ad_soyad=str(row["ad_soyad"]),
        email=str(row["email"]),
        role=str(row["role"]),
        active=True,
        apartment_ids=apt_ids,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> CurrentUser:
    """HTTP Bearer token'ı doğrular ve güncel CurrentUser nesnesini döndürür."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AppError(401, "AUTH_REQUIRED", "Bu işlem için oturum açmanız gerekir.")

    user_id = decode_access_token(credentials.credentials)
    with db_session() as conn:
        return load_active_user_by_id(conn, user_id)


def require_roles(*allowed_roles: str) -> Callable[..., CurrentUser]:
    """Belirtilen roller dışındaki erişimleri 403 ile engelleyen bağımlılık üretir."""
    allowed_set = set(allowed_roles)

    def _dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_set:
            raise AppError(403, "FORBIDDEN", "Bu işlem için yetkiniz bulunmamaktadır.")
        return user

    return _dependency


def ensure_apartment_access(user: CurrentUser, apartment_id: int) -> None:
    """Site sakininin yalnızca kendi aktif dairesine erişebilmesini doğrular.

    Başka daireye ait kaynaklarda bilgi sızıntısını önlemek için 404 döndürülür.
    """
    if user.role == "RESIDENT" and apartment_id not in user.apartment_ids:
        raise AppError(404, "RESOURCE_NOT_FOUND", "İstenen kayıt bulunamadı.")


# ---------------------------------------------------------------------------
# Basit bellek içi kayan pencere hız sınırlayıcı (tek sunucu MVP)
# ---------------------------------------------------------------------------

class SlidingWindowRateLimiter:
    """Giriş denemeleri ve açık QR doğrulama uç noktası için kayan pencere hız sınırlayıcı."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_and_record(self, key: str, max_requests: int, window_seconds: int) -> None:
        """Limit aşılmışsa 429 AppError fırlatır; değilse isteği kaydeder."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise AppError(
                    429,
                    "RATE_LIMITED",
                    "Çok fazla istek gönderildi. Lütfen kısa süre sonra tekrar deneyin.",
                )
            bucket.append(now)

    def is_limited(self, key: str, max_requests: int, window_seconds: int) -> bool:
        """Kaydetmeden limit durumunu kontrol eder (başarısız giriş denemesi için)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            return len(bucket) >= max_requests

    def record_failure(self, key: str, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            bucket.append(now)

    def clear_key(self, key: str) -> None:
        with self._lock:
            self._buckets.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


login_rate_limiter = SlidingWindowRateLimiter()
verify_rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    """İstemci IP adresini güvenli biçimde okur."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
