"""İş kuralları ve atomik veri erişim servis katmanı.

Tüm finansal işlemler kuruş cinsinden tam sayı (int) ve BEGIN IMMEDIATE
atomik transaction kapsamında yürütülür.
"""

from __future__ import annotations

import secrets
import sqlite3
from pathlib import Path
from typing import Any

from src.db import db_session, write_audit_log, write_transaction
from src.fatura import ReceiptPdfData, generate_receipt_pdf
from src.schemas import (
    AccessibleApartment,
    ApartmentCreate,
    ApartmentResidentClose,
    ApartmentResidentCreate,
    ApartmentResidentResponse,
    ApartmentResponse,
    ApprovePaymentResponse,
    BlockCreate,
    BlockResponse,
    DueBatchCreate,
    DueBatchResponse,
    DueResponse,
    FinanceSummaryResponse,
    ManualPaymentCreate,
    MeResponse,
    MonthlyFinanceItem,
    PaymentRequestResponse,
    PaymentResponse,
    ReceiptResponse,
    ResidentSummaryResponse,
    ResidentUserCreate,
    TokenResponse,
    TransactionCreate,
    TransactionResponse,
    UserResponse,
)
from src.security import (
    CurrentUser,
    create_access_token,
    ensure_apartment_access,
    hash_password,
    login_rate_limiter,
    verify_password,
)
from src.utils import (
    AppError,
    MAX_ATTACHMENT_BYTES,
    build_verify_url,
    calculate_collection_rate,
    detect_allowed_image_type,
    generate_file_key,
    get_logger,
    load_settings,
    safe_private_path,
    site_today_iso,
    utc_now_iso,
    validate_iso_date,
    validate_period,
)

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Yardımcı hesaplama fonksiyonları
# ---------------------------------------------------------------------------

def compute_due_status(
    amount_kurus: int,
    paid_kurus: int,
    due_date: str,
    today_iso: str | None = None,
) -> str:
    """Aidat borç durumunu belirler. OVERDUE, kısmi ödemeye göre önceliklidir."""
    remaining = amount_kurus - paid_kurus
    if remaining <= 0:
        return "PAID"
    ref_today = today_iso or site_today_iso()
    if due_date < ref_today:
        return "OVERDUE"
    if paid_kurus > 0:
        return "PARTIAL"
    return "UNPAID"


def _get_due_remaining(conn: sqlite3.Connection, due_id: int) -> tuple[sqlite3.Row, int, int]:
    """Borç satırını, ödenmiş tutarı ve kalan borcu döndürür."""
    due_row = conn.execute(
        """
        SELECT d.id, d.apartment_id, d.period, d.due_date, d.amount_kurus,
               a.number AS apartment_number, b.name AS block_name
        FROM dues d
        JOIN apartments a ON a.id = d.apartment_id
        JOIN blocks b ON b.id = a.block_id
        WHERE d.id = ?
        """,
        (due_id,),
    ).fetchone()
    if not due_row:
        raise AppError(404, "DUE_NOT_FOUND", "Belirtilen aidat borcu bulunamadı.")

    paid_row = conn.execute(
        "SELECT COALESCE(SUM(amount_kurus), 0) AS total_paid FROM payments WHERE due_id = ?",
        (due_id,),
    ).fetchone()
    paid_kurus = int(paid_row["total_paid"])
    remaining_kurus = int(due_row["amount_kurus"]) - paid_kurus
    return due_row, paid_kurus, remaining_kurus


def _generate_unique_verification_token(conn: sqlite3.Connection) -> str:
    """Tahmin edilemeyen, DB'de benzersiz QR doğrulama kodu üretir."""
    for _ in range(10):
        token = secrets.token_urlsafe(32)
        exists = conn.execute(
            "SELECT 1 FROM receipts WHERE verification_token = ?", (token,)
        ).fetchone()
        if not exists:
            return token
    raise AppError(500, "TOKEN_GENERATION_FAILED", "Doğrulama kodu üretilemedi.")


def _fetch_accessible_apartments(
    conn: sqlite3.Connection, user_id: int
) -> list[AccessibleApartment]:
    rows = conn.execute(
        """
        SELECT a.id, a.block_id, b.name AS block_name, a.number, a.floor, ar.relation_type
        FROM apartment_residents ar
        JOIN apartments a ON a.id = ar.apartment_id
        JOIN blocks b ON b.id = a.block_id
        WHERE ar.user_id = ? AND ar.end_date IS NULL
        ORDER BY b.name ASC, a.number ASC
        """,
        (user_id,),
    ).fetchall()
    return [
        AccessibleApartment(
            id=int(r["id"]),
            block_id=int(r["block_id"]),
            block_name=str(r["block_name"]),
            number=str(r["number"]),
            floor=int(r["floor"]),
            relation_type=str(r["relation_type"]),
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Kimlik Doğrulama Servisleri
# ---------------------------------------------------------------------------

def authenticate_user(email: str, password: str, client_ip: str) -> TokenResponse:
    """Kullanıcı girişini doğrular, başarısız denemeleri sınırlar ve JWT üretir."""
    settings = load_settings()
    norm_email = email.strip().lower()
    rate_key = f"{client_ip}:{norm_email}"

    if login_rate_limiter.is_limited(
        rate_key,
        settings.login_rate_limit_max_attempts,
        settings.login_rate_limit_window_seconds,
    ):
        raise AppError(
            429,
            "TOO_MANY_LOGIN_ATTEMPTS",
            "Çok fazla başarısız giriş denemesi yapıldı. Lütfen daha sonra tekrar deneyin.",
        )

    with db_session() as conn:
        row = conn.execute(
            "SELECT id, password_hash, role, active FROM users WHERE email = ?",
            (norm_email,),
        ).fetchone()

        if not row or not verify_password(password, str(row["password_hash"])):
            login_rate_limiter.record_failure(
                rate_key, settings.login_rate_limit_window_seconds
            )
            with write_transaction(conn):
                write_audit_log(
                    conn,
                    actor_id=int(row["id"]) if row else None,
                    action="LOGIN_FAILED",
                    target_type="auth",
                    detail=f"ip={client_ip}",
                )
            raise AppError(
                401,
                "INVALID_CREDENTIALS",
                "E-posta veya parola hatalı.",
            )

        if int(row["active"]) != 1:
            raise AppError(401, "INACTIVE_USER", "Hesabınız pasif durumdadır.")

        user_id = int(row["id"])
        login_rate_limiter.clear_key(rate_key)
        token, expires_in = create_access_token(user_id)

        with write_transaction(conn):
            write_audit_log(
                conn,
                actor_id=user_id,
                action="LOGIN_SUCCESS",
                target_type="auth",
                detail=f"role={row['role']}",
            )

    return TokenResponse(access_token=token, token_type="bearer", expires_in=expires_in)


def get_me_info(user: CurrentUser) -> MeResponse:
    """Giriş yapmış kullanıcının profil ve aktif daire bilgilerini döndürür."""
    with db_session() as conn:
        apts = _fetch_accessible_apartments(conn, user.id)
    return MeResponse(
        id=user.id,
        ad_soyad=user.ad_soyad,
        email=user.email,
        role=user.role,
        apartments=apts,
    )


# ---------------------------------------------------------------------------
# Blok, Daire ve Sakin Yönetimi
# ---------------------------------------------------------------------------

def list_blocks() -> list[BlockResponse]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, name, active FROM blocks ORDER BY name ASC"
        ).fetchall()
    return [
        BlockResponse(id=int(r["id"]), name=str(r["name"]), active=bool(r["active"]))
        for r in rows
    ]


def create_block(actor: CurrentUser, payload: BlockCreate) -> BlockResponse:
    with db_session() as conn:
        try:
            with write_transaction(conn):
                cur = conn.execute(
                    "INSERT INTO blocks (name, active) VALUES (?, 1)",
                    (payload.name,),
                )
                block_id = int(cur.lastrowid)
                write_audit_log(
                    conn, actor.id, "BLOCK_CREATED", "block", block_id, f"name={payload.name}"
                )
        except sqlite3.IntegrityError as exc:
            raise AppError(409, "BLOCK_ALREADY_EXISTS", "Bu isimde bir blok zaten mevcut.") from exc

    return BlockResponse(id=block_id, name=payload.name, active=True)


def list_apartments(block_id: int | None = None, active_only: bool = False) -> list[ApartmentResponse]:
    sql = """
        SELECT a.id, a.block_id, b.name AS block_name, a.number, a.floor, a.active
        FROM apartments a
        JOIN blocks b ON b.id = a.block_id
        WHERE 1=1
    """
    params: list[Any] = []
    if block_id is not None:
        sql += " AND a.block_id = ?"
        params.append(block_id)
    if active_only:
        sql += " AND a.active = 1"
    sql += " ORDER BY b.name ASC, a.number ASC"

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [
        ApartmentResponse(
            id=int(r["id"]),
            block_id=int(r["block_id"]),
            block_name=str(r["block_name"]),
            number=str(r["number"]),
            floor=int(r["floor"]),
            active=bool(r["active"]),
        )
        for r in rows
    ]


def create_apartment(actor: CurrentUser, payload: ApartmentCreate) -> ApartmentResponse:
    with db_session() as conn:
        block = conn.execute(
            "SELECT id, name FROM blocks WHERE id = ?", (payload.block_id,)
        ).fetchone()
        if not block:
            raise AppError(404, "BLOCK_NOT_FOUND", "Belirtilen blok bulunamadı.")

        try:
            with write_transaction(conn):
                cur = conn.execute(
                    "INSERT INTO apartments (block_id, number, floor, active) VALUES (?, ?, ?, 1)",
                    (payload.block_id, payload.number, payload.floor),
                )
                apt_id = int(cur.lastrowid)
                write_audit_log(
                    conn,
                    actor.id,
                    "APARTMENT_CREATED",
                    "apartment",
                    apt_id,
                    f"block={block['name']}, no={payload.number}",
                )
        except sqlite3.IntegrityError as exc:
            raise AppError(
                409,
                "APARTMENT_ALREADY_EXISTS",
                "Bu blokta aynı daire numarası zaten kayıtlıdır.",
            ) from exc

    return ApartmentResponse(
        id=apt_id,
        block_id=payload.block_id,
        block_name=str(block["name"]),
        number=payload.number,
        floor=payload.floor,
        active=True,
    )


def update_apartment_status(actor: CurrentUser, apartment_id: int, active: bool) -> ApartmentResponse:
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT a.id, a.block_id, b.name AS block_name, a.number, a.floor
            FROM apartments a JOIN blocks b ON b.id = a.block_id
            WHERE a.id = ?
            """,
            (apartment_id,),
        ).fetchone()
        if not row:
            raise AppError(404, "APARTMENT_NOT_FOUND", "Daire bulunamadı.")

        with write_transaction(conn):
            conn.execute(
                "UPDATE apartments SET active = ? WHERE id = ?",
                (1 if active else 0, apartment_id),
            )
            write_audit_log(
                conn,
                actor.id,
                "APARTMENT_STATUS_UPDATED",
                "apartment",
                apartment_id,
                f"active={active}",
            )

    return ApartmentResponse(
        id=int(row["id"]),
        block_id=int(row["block_id"]),
        block_name=str(row["block_name"]),
        number=str(row["number"]),
        floor=int(row["floor"]),
        active=active,
    )


def list_users() -> list[UserResponse]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, ad_soyad, email, role, active, created_at FROM users ORDER BY id ASC"
        ).fetchall()
    return [
        UserResponse(
            id=int(r["id"]),
            ad_soyad=str(r["ad_soyad"]),
            email=str(r["email"]),
            role=str(r["role"]),
            active=bool(r["active"]),
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


def create_resident_user(actor: CurrentUser, payload: ResidentUserCreate) -> UserResponse:
    """Yeni site sakini hesabı oluşturur. Rol sunucuda sabit RESIDENT olarak atanır."""
    norm_email = payload.email.strip().lower()
    if "@" not in norm_email or "." not in norm_email.split("@")[-1]:
        raise AppError(400, "INVALID_EMAIL", "Geçerli bir e-posta adresi giriniz.")

    pw_hash = hash_password(payload.password)
    now = utc_now_iso()

    with db_session() as conn:
        try:
            with write_transaction(conn):
                cur = conn.execute(
                    """
                    INSERT INTO users (ad_soyad, email, password_hash, role, active, created_at)
                    VALUES (?, ?, ?, 'RESIDENT', 1, ?)
                    """,
                    (payload.ad_soyad, norm_email, pw_hash, now),
                )
                user_id = int(cur.lastrowid)
                write_audit_log(
                    conn, actor.id, "RESIDENT_USER_CREATED", "user", user_id, "role=RESIDENT"
                )
        except sqlite3.IntegrityError as exc:
            raise AppError(409, "EMAIL_ALREADY_EXISTS", "Bu e-posta adresi zaten kayıtlıdır.") from exc

    return UserResponse(
        id=user_id,
        ad_soyad=payload.ad_soyad,
        email=norm_email,
        role="RESIDENT",
        active=True,
        created_at=now,
    )


def list_apartment_residents(apartment_id: int) -> list[ApartmentResidentResponse]:
    with db_session() as conn:
        apt = conn.execute("SELECT id FROM apartments WHERE id = ?", (apartment_id,)).fetchone()
        if not apt:
            raise AppError(404, "APARTMENT_NOT_FOUND", "Daire bulunamadı.")
        rows = conn.execute(
            """
            SELECT ar.id, ar.apartment_id, ar.user_id, u.ad_soyad, u.email,
                   ar.relation_type, ar.start_date, ar.end_date
            FROM apartment_residents ar
            JOIN users u ON u.id = ar.user_id
            WHERE ar.apartment_id = ?
            ORDER BY ar.end_date IS NOT NULL ASC, ar.start_date DESC
            """,
            (apartment_id,),
        ).fetchall()
    return [
        ApartmentResidentResponse(
            id=int(r["id"]),
            apartment_id=int(r["apartment_id"]),
            user_id=int(r["user_id"]),
            user_ad_soyad=str(r["ad_soyad"]),
            user_email=str(r["email"]),
            relation_type=str(r["relation_type"]),
            start_date=str(r["start_date"]),
            end_date=str(r["end_date"]) if r["end_date"] is not None else None,
        )
        for r in rows
    ]


def assign_resident_to_apartment(
    actor: CurrentUser, apartment_id: int, payload: ApartmentResidentCreate
) -> ApartmentResidentResponse:
    start_date = validate_iso_date(payload.start_date)

    with db_session() as conn:
        apt = conn.execute("SELECT id FROM apartments WHERE id = ?", (apartment_id,)).fetchone()
        if not apt:
            raise AppError(404, "APARTMENT_NOT_FOUND", "Daire bulunamadı.")

        u_row = conn.execute(
            "SELECT id, ad_soyad, email, role, active FROM users WHERE id = ?",
            (payload.user_id,),
        ).fetchone()
        if not u_row:
            raise AppError(404, "USER_NOT_FOUND", "Kullanıcı bulunamadı.")
        if str(u_row["role"]) != "RESIDENT":
            raise AppError(
                400,
                "INVALID_RESIDENT_ROLE",
                "Yalnızca RESIDENT rolündeki kullanıcılar daireye sakin olarak bağlanabilir.",
            )

        try:
            with write_transaction(conn):
                cur = conn.execute(
                    """
                    INSERT INTO apartment_residents (apartment_id, user_id, relation_type, start_date, end_date)
                    VALUES (?, ?, ?, ?, NULL)
                    """,
                    (apartment_id, payload.user_id, payload.relation_type, start_date),
                )
                rel_id = int(cur.lastrowid)
                write_audit_log(
                    conn,
                    actor.id,
                    "RESIDENT_ASSIGNED",
                    "apartment_resident",
                    rel_id,
                    f"apt={apartment_id}, user={payload.user_id}, type={payload.relation_type}",
                )
        except sqlite3.IntegrityError as exc:
            raise AppError(
                409,
                "RELATION_ALREADY_ACTIVE",
                "Bu kullanıcının ilgili dairede aynı türde aktif ilişkisi zaten mevcut.",
            ) from exc

    return ApartmentResidentResponse(
        id=rel_id,
        apartment_id=apartment_id,
        user_id=payload.user_id,
        user_ad_soyad=str(u_row["ad_soyad"]),
        user_email=str(u_row["email"]),
        relation_type=payload.relation_type,
        start_date=start_date,
        end_date=None,
    )


def close_apartment_resident(
    actor: CurrentUser,
    apartment_id: int,
    relation_id: int,
    payload: ApartmentResidentClose,
) -> ApartmentResidentResponse:
    end_date = validate_iso_date(payload.end_date)

    with db_session() as conn:
        row = conn.execute(
            """
            SELECT ar.id, ar.apartment_id, ar.user_id, ar.relation_type, ar.start_date, ar.end_date,
                   u.ad_soyad, u.email
            FROM apartment_residents ar
            JOIN users u ON u.id = ar.user_id
            WHERE ar.id = ? AND ar.apartment_id = ?
            """,
            (relation_id, apartment_id),
        ).fetchone()
        if not row:
            raise AppError(404, "RELATION_NOT_FOUND", "Daire-sakin ilişkisi bulunamadı.")
        if row["end_date"] is not None:
            raise AppError(409, "RELATION_ALREADY_CLOSED", "Bu daire ilişkisi zaten kapatılmıştır.")
        if end_date < str(row["start_date"]):
            raise AppError(
                400, "INVALID_END_DATE", "Bitiş tarihi başlangıç tarihinden önce olamaz."
            )

        with write_transaction(conn):
            conn.execute(
                "UPDATE apartment_residents SET end_date = ? WHERE id = ?",
                (end_date, relation_id),
            )
            write_audit_log(
                conn,
                actor.id,
                "RESIDENT_RELATION_CLOSED",
                "apartment_resident",
                relation_id,
                f"apt={apartment_id}, end={end_date}",
            )

    return ApartmentResidentResponse(
        id=int(row["id"]),
        apartment_id=int(row["apartment_id"]),
        user_id=int(row["user_id"]),
        user_ad_soyad=str(row["ad_soyad"]),
        user_email=str(row["email"]),
        relation_type=str(row["relation_type"]),
        start_date=str(row["start_date"]),
        end_date=end_date,
    )


# ---------------------------------------------------------------------------
# Aidat ve Borç Yönetimi
# ---------------------------------------------------------------------------

def create_batch_dues(actor: CurrentUser, payload: DueBatchCreate) -> DueBatchResponse:
    """Aktif dairelere seçilen dönem için toplu aidat tahakkuku oluşturur."""
    period = validate_period(payload.period)
    due_date = validate_iso_date(payload.due_date)
    now = utc_now_iso()

    created_count = 0
    skipped_count = 0

    with db_session() as conn:
        with write_transaction(conn):
            apt_rows = conn.execute(
                """
                SELECT a.id
                FROM apartments a
                JOIN blocks b ON b.id = a.block_id
                WHERE a.active = 1 AND b.active = 1
                ORDER BY a.id ASC
                """
            ).fetchall()

            for apt in apt_rows:
                apt_id = int(apt["id"])
                existing = conn.execute(
                    "SELECT id FROM dues WHERE apartment_id = ? AND period = ?",
                    (apt_id, period),
                ).fetchone()
                if existing:
                    skipped_count += 1
                    continue

                conn.execute(
                    """
                    INSERT INTO dues (apartment_id, period, due_date, amount_kurus, created_by, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (apt_id, period, due_date, payload.amount_kurus, actor.id, now),
                )
                created_count += 1

            write_audit_log(
                conn,
                actor.id,
                "DUES_BATCH_CREATED",
                "due",
                None,
                f"period={period}, amount={payload.amount_kurus}, created={created_count}, skipped={skipped_count}",
            )

    return DueBatchResponse(
        period=period,
        due_date=due_date,
        amount_kurus=payload.amount_kurus,
        created_count=created_count,
        skipped_count=skipped_count,
    )


def list_dues(
    user: CurrentUser,
    period: str | None = None,
    apartment_id: int | None = None,
) -> list[DueResponse]:
    """Kullanıcının rolüne ve daire yetkisine göre borç listesini döndürür."""
    if period is not None:
        period = validate_period(period)

    if user.role == "RESIDENT":
        if apartment_id is not None:
            ensure_apartment_access(user, apartment_id)
        if not user.apartment_ids:
            return []

    sql = """
        SELECT d.id, d.apartment_id, b.name AS block_name, a.number AS apartment_number,
               d.period, d.due_date, d.amount_kurus,
               COALESCE(SUM(p.amount_kurus), 0) AS paid_kurus
        FROM dues d
        JOIN apartments a ON a.id = d.apartment_id
        JOIN blocks b ON b.id = a.block_id
        LEFT JOIN payments p ON p.due_id = d.id
        WHERE 1=1
    """
    params: list[Any] = []

    if period is not None:
        sql += " AND d.period = ?"
        params.append(period)

    if apartment_id is not None:
        sql += " AND d.apartment_id = ?"
        params.append(apartment_id)
    elif user.role == "RESIDENT":
        placeholders = ",".join("?" for _ in user.apartment_ids)
        sql += f" AND d.apartment_id IN ({placeholders})"
        params.extend(user.apartment_ids)

    sql += " GROUP BY d.id ORDER BY d.period DESC, b.name ASC, a.number ASC"

    today = site_today_iso()
    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()

    results: list[DueResponse] = []
    for r in rows:
        amount = int(r["amount_kurus"])
        paid = int(r["paid_kurus"])
        remaining = amount - paid
        status = compute_due_status(amount, paid, str(r["due_date"]), today)
        results.append(
            DueResponse(
                id=int(r["id"]),
                apartment_id=int(r["apartment_id"]),
                block_name=str(r["block_name"]),
                apartment_number=str(r["apartment_number"]),
                period=str(r["period"]),
                due_date=str(r["due_date"]),
                amount_kurus=amount,
                paid_kurus=paid,
                remaining_kurus=remaining,
                status=status,  # type: ignore[arg-type]
            )
        )
    return results


# ---------------------------------------------------------------------------
# Ödeme Bildirimleri, Atomik Onay / Ret ve Manuel Ödeme
# ---------------------------------------------------------------------------

def create_payment_request(
    user: CurrentUser,
    due_id: int,
    amount_kurus: int,
    reference: str,
    attachment_bytes: bytes | None = None,
) -> PaymentRequestResponse:
    """Site sakininin ödeme bildirimi ve isteğe bağlı dekont yüklemesini kaydeder."""
    if not isinstance(amount_kurus, int) or amount_kurus <= 0:
        raise AppError(400, "INVALID_AMOUNT", "Ödeme tutarı sıfırdan büyük tam sayı kuruş olmalıdır.")
    cleaned_ref = reference.strip()
    if len(cleaned_ref) < 2 or len(cleaned_ref) > 120:
        raise AppError(400, "INVALID_REFERENCE", "Ödeme referansı 2-120 karakter olmalıdır.")

    saved_key: str | None = None
    saved_path: Path | None = None
    settings = load_settings()

    if attachment_bytes is not None:
        if len(attachment_bytes) == 0:
            raise AppError(400, "EMPTY_FILE", "Yüklenen dekont dosyası boş olamaz.")
        if len(attachment_bytes) > MAX_ATTACHMENT_BYTES:
            raise AppError(413, "FILE_TOO_LARGE", "Dekont dosyası en fazla 5 MB olabilir.")
        ext, _mime = detect_allowed_image_type(attachment_bytes)
        saved_key = generate_file_key("attachments", ext)
        saved_path = safe_private_path(settings.private_files_dir, saved_key)

    now = utc_now_iso()

    try:
        with db_session() as conn:
            due_row, _paid, remaining = _get_due_remaining(conn, due_id)
            ensure_apartment_access(user, int(due_row["apartment_id"]))

            if remaining <= 0:
                raise AppError(400, "DUE_ALREADY_PAID", "Bu borç zaten tamamen ödenmiştir.")
            if amount_kurus > remaining:
                raise AppError(
                    400,
                    "AMOUNT_EXCEEDS_REMAINING",
                    "Bildirilen tutar kalan borcu aşamaz.",
                )

            if saved_path is not None and attachment_bytes is not None:
                saved_path.parent.mkdir(parents=True, exist_ok=True)
                saved_path.write_bytes(attachment_bytes)

            with write_transaction(conn):
                cur = conn.execute(
                    """
                    INSERT INTO payment_requests
                        (due_id, resident_id, amount_kurus, reference, attachment_key, status, created_at)
                    VALUES (?, ?, ?, ?, ?, 'PENDING', ?)
                    """,
                    (due_id, user.id, amount_kurus, cleaned_ref, saved_key, now),
                )
                req_id = int(cur.lastrowid)
                write_audit_log(
                    conn,
                    user.id,
                    "PAYMENT_REQUEST_CREATED",
                    "payment_request",
                    req_id,
                    f"due={due_id}, amount={amount_kurus}",
                )
    except Exception:
        if saved_path is not None and saved_path.exists():
            saved_path.unlink(missing_ok=True)
        raise

    return PaymentRequestResponse(
        id=req_id,
        due_id=due_id,
        apartment_id=int(due_row["apartment_id"]),
        block_name=str(due_row["block_name"]),
        apartment_number=str(due_row["apartment_number"]),
        period=str(due_row["period"]),
        resident_id=user.id,
        resident_name=user.ad_soyad,
        amount_kurus=amount_kurus,
        reference=cleaned_ref,
        has_attachment=saved_key is not None,
        status="PENDING",
        reviewed_by=None,
        reviewed_at=None,
        rejection_reason=None,
        created_at=now,
    )


def list_payment_requests(
    user: CurrentUser, status: str | None = None
) -> list[PaymentRequestResponse]:
    sql = """
        SELECT pr.id, pr.due_id, d.apartment_id, b.name AS block_name,
               a.number AS apartment_number, d.period, pr.resident_id,
               u.ad_soyad AS resident_name, pr.amount_kurus, pr.reference,
               pr.attachment_key, pr.status, pr.reviewed_by, pr.reviewed_at,
               pr.rejection_reason, pr.created_at
        FROM payment_requests pr
        JOIN dues d ON d.id = pr.due_id
        JOIN apartments a ON a.id = d.apartment_id
        JOIN blocks b ON b.id = a.block_id
        JOIN users u ON u.id = pr.resident_id
        WHERE 1=1
    """
    params: list[Any] = []
    if status is not None:
        cleaned_status = status.strip().upper()
        if cleaned_status not in ("PENDING", "APPROVED", "REJECTED"):
            raise AppError(400, "INVALID_STATUS", "Geçersiz bildirim durumu.")
        sql += " AND pr.status = ?"
        params.append(cleaned_status)

    if user.role == "RESIDENT":
        if not user.apartment_ids:
            return []
        placeholders = ",".join("?" for _ in user.apartment_ids)
        sql += f" AND d.apartment_id IN ({placeholders})"
        params.extend(user.apartment_ids)

    sql += " ORDER BY pr.created_at DESC, pr.id DESC"

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [
        PaymentRequestResponse(
            id=int(r["id"]),
            due_id=int(r["due_id"]),
            apartment_id=int(r["apartment_id"]),
            block_name=str(r["block_name"]),
            apartment_number=str(r["apartment_number"]),
            period=str(r["period"]),
            resident_id=int(r["resident_id"]),
            resident_name=str(r["resident_name"]),
            amount_kurus=int(r["amount_kurus"]),
            reference=str(r["reference"]),
            has_attachment=r["attachment_key"] is not None,
            status=str(r["status"]),
            reviewed_by=int(r["reviewed_by"]) if r["reviewed_by"] is not None else None,
            reviewed_at=str(r["reviewed_at"]) if r["reviewed_at"] is not None else None,
            rejection_reason=str(r["rejection_reason"]) if r["rejection_reason"] is not None else None,
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


def get_payment_request_attachment_path(user: CurrentUser, request_id: int) -> tuple[Path, str]:
    """Yetki kontrolü sonrası özel dekont dosya yolunu ve MIME türünü döndürür."""
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT pr.attachment_key, d.apartment_id
            FROM payment_requests pr
            JOIN dues d ON d.id = pr.due_id
            WHERE pr.id = ?
            """,
            (request_id,),
        ).fetchone()
        if not row:
            raise AppError(404, "PAYMENT_REQUEST_NOT_FOUND", "Ödeme bildirimi bulunamadı.")
        ensure_apartment_access(user, int(row["apartment_id"]))
        key = row["attachment_key"]
        if not key:
            raise AppError(404, "ATTACHMENT_NOT_FOUND", "Bu bildirime ait dekont dosyası bulunmamaktadır.")

    settings = load_settings()
    path = safe_private_path(settings.private_files_dir, str(key))
    if not path.exists():
        raise AppError(404, "ATTACHMENT_NOT_FOUND", "Dekont dosyası sunucuda bulunamadı.")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return path, mime


def _record_payment_atomic(
    conn: sqlite3.Connection,
    *,
    actor: CurrentUser,
    due_id: int,
    amount_kurus: int,
    paid_at: str,
    idempotency_key: str,
    request_id: int | None,
    description: str,
    note: str | None = None,
) -> tuple[PaymentResponse, int, str, int, str, str]:
    """Mevcut BEGIN IMMEDIATE transaction içinde ödeme, gelir, makbuz ve audit log kaydeder."""
    due_row, paid_before, remaining_before = _get_due_remaining(conn, due_id)

    if remaining_before <= 0:
        raise AppError(400, "DUE_ALREADY_PAID", "Bu borç kapatılmıştır.")
    if amount_kurus > remaining_before:
        raise AppError(400, "AMOUNT_EXCEEDS_REMAINING", "Ödeme tutarı kalan borcu aşamaz.")

    existing_key = conn.execute(
        "SELECT id FROM payments WHERE idempotency_key = ?", (idempotency_key,)
    ).fetchone()
    if existing_key:
        raise AppError(
            409,
            "DUPLICATE_PAYMENT",
            "Bu işlem anahtarıyla ödeme zaten kaydedilmiştir.",
        )

    now = utc_now_iso()
    tx_date = paid_at[:10]

    # 1. Ödeme kaydı
    cur = conn.execute(
        """
        INSERT INTO payments (due_id, request_id, amount_kurus, paid_at, recorded_by, idempotency_key, note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (due_id, request_id, amount_kurus, paid_at, actor.id, idempotency_key, note, now),
    )
    payment_id = int(cur.lastrowid)

    # 2. Gelir defteri kaydı (kasa artışı)
    conn.execute(
        """
        INSERT INTO financial_transactions
            (direction, category, amount_kurus, transaction_date, description, payment_id, created_by, created_at)
        VALUES ('INCOME', 'Aidat Tahsilatı', ?, ?, ?, ?, ?, ?)
        """,
        (amount_kurus, tx_date, description, payment_id, actor.id, now),
    )

    # 3. Benzersiz makbuz kaydı + tahmin edilemeyen QR doğrulama kodu
    year_str = tx_date[:4]
    receipt_no = f"MKB-{year_str}-{payment_id:06d}"
    verification_token = _generate_unique_verification_token(conn)

    r_cur = conn.execute(
        """
        INSERT INTO receipts
            (payment_id, receipt_no, verification_token, verification_status, pdf_status, file_key, created_at)
        VALUES (?, ?, ?, 'ACTIVE', 'PENDING', NULL, ?)
        """,
        (payment_id, receipt_no, verification_token, now),
    )
    receipt_id = int(r_cur.lastrowid)

    # 4. Audit log (token veya sır yazılmaz)
    write_audit_log(
        conn,
        actor.id,
        "PAYMENT_RECORDED",
        "payment",
        payment_id,
        f"due={due_id}, amount={amount_kurus}, receipt={receipt_no}",
    )

    new_paid = paid_before + amount_kurus
    new_remaining = int(due_row["amount_kurus"]) - new_paid
    new_status = compute_due_status(
        int(due_row["amount_kurus"]), new_paid, str(due_row["due_date"])
    )

    payment_resp = PaymentResponse(
        id=payment_id,
        due_id=due_id,
        apartment_id=int(due_row["apartment_id"]),
        block_name=str(due_row["block_name"]),
        apartment_number=str(due_row["apartment_number"]),
        period=str(due_row["period"]),
        request_id=request_id,
        amount_kurus=amount_kurus,
        paid_at=paid_at,
        recorded_by=actor.id,
        receipt_id=receipt_id,
        receipt_no=receipt_no,
        created_at=now,
    )
    return payment_resp, new_remaining, new_status, receipt_id, receipt_no, verification_token


def try_generate_pdf_for_receipt(receipt_id: int) -> str:
    """DB transaction dışında PDF makbuz üretir; hata halinde ödemeyi bozmadan FAILED işaretler."""
    settings = load_settings()

    with db_session() as conn:
        row = conn.execute(
            """
            SELECT r.id, r.receipt_no, r.verification_token, r.file_key, r.created_at,
                   p.amount_kurus, p.paid_at, p.note, p.request_id,
                   d.period, a.number AS apartment_number, b.name AS block_name,
                   COALESCE(ru.ad_soyad, (
                       SELECT u2.ad_soyad FROM apartment_residents ar2
                       JOIN users u2 ON u2.id = ar2.user_id
                       WHERE ar2.apartment_id = d.apartment_id AND ar2.end_date IS NULL
                       ORDER BY ar2.id ASC LIMIT 1
                   ), 'Site Sakini') AS payer_name,
                   pr.reference AS req_reference
            FROM receipts r
            JOIN payments p ON p.id = r.payment_id
            JOIN dues d ON d.id = p.due_id
            JOIN apartments a ON a.id = d.apartment_id
            JOIN blocks b ON b.id = a.block_id
            LEFT JOIN payment_requests pr ON pr.id = p.request_id
            LEFT JOIN users ru ON ru.id = pr.resident_id
            WHERE r.id = ?
            """,
            (receipt_id,),
        ).fetchone()
        if not row:
            raise AppError(404, "RECEIPT_NOT_FOUND", "Makbuz kaydı bulunamadı.")

    desc_parts = [f"{row['period']} dönemi aidat tahsilatı"]
    if row["req_reference"]:
        desc_parts.append(f"Ref: {row['req_reference']}")
    elif row["note"]:
        desc_parts.append(str(row["note"]))

    pdf_data = ReceiptPdfData(
        receipt_no=str(row["receipt_no"]),
        verification_token=str(row["verification_token"]),
        site_name=settings.site_name,
        paid_at=str(row["paid_at"]),
        created_at=str(row["created_at"]),
        block_name=str(row["block_name"]),
        apartment_number=str(row["apartment_number"]),
        period=str(row["period"]),
        payer_name=str(row["payer_name"]),
        amount_kurus=int(row["amount_kurus"]),
        description=" — ".join(desc_parts),
    )

    try:
        file_key = generate_receipt_pdf(
            pdf_data,
            private_files_dir=settings.private_files_dir,
            existing_file_key=str(row["file_key"]) if row["file_key"] else None,
            verify_base_url=settings.verify_base_url,
        )
        new_status = "READY"
    except Exception:
        logger.exception("PDF makbuz üretimi başarısız oldu (receipt_id=%s).", receipt_id)
        file_key = str(row["file_key"]) if row["file_key"] else None
        new_status = "FAILED"

    with db_session() as conn:
        with write_transaction(conn):
            conn.execute(
                "UPDATE receipts SET pdf_status = ?, file_key = ? WHERE id = ?",
                (new_status, file_key, receipt_id),
            )
    return new_status


def approve_payment_request(actor: CurrentUser, request_id: int) -> ApprovePaymentResponse:
    """Ödeme bildirimini atomik olarak onaylar, ardından PDF makbuzu üretir."""
    now = utc_now_iso()
    today = site_today_iso()

    with db_session() as conn:
        with write_transaction(conn):
            req_row = conn.execute(
                """
                SELECT pr.id, pr.due_id, pr.amount_kurus, pr.reference, pr.status,
                       d.period, b.name AS block_name, a.number AS apartment_number
                FROM payment_requests pr
                JOIN dues d ON d.id = pr.due_id
                JOIN apartments a ON a.id = d.apartment_id
                JOIN blocks b ON b.id = a.block_id
                WHERE pr.id = ?
                """,
                (request_id,),
            ).fetchone()
            if not req_row:
                raise AppError(404, "PAYMENT_REQUEST_NOT_FOUND", "Ödeme bildirimi bulunamadı.")
            if str(req_row["status"]) != "PENDING":
                raise AppError(
                    409,
                    "PAYMENT_REQUEST_ALREADY_REVIEWED",
                    "Bu ödeme bildirimi daha önce işleme alınmıştır.",
                )

            conn.execute(
                """
                UPDATE payment_requests
                SET status = 'APPROVED', reviewed_by = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (actor.id, now, request_id),
            )

            desc = (
                f"{req_row['block_name']} Daire {req_row['apartment_number']} "
                f"{req_row['period']} aidat ödemesi (Ref: {req_row['reference']})"
            )
            payment_resp, remaining, due_status, receipt_id, receipt_no, v_token = (
                _record_payment_atomic(
                    conn,
                    actor=actor,
                    due_id=int(req_row["due_id"]),
                    amount_kurus=int(req_row["amount_kurus"]),
                    paid_at=today,
                    idempotency_key=f"request-{request_id}",
                    request_id=request_id,
                    description=desc,
                    note=f"Ref: {req_row['reference']}",
                )
            )

    # DB commit sonrası PDF üretimi (hata olursa ödeme tekrarlanmaz)
    pdf_status = try_generate_pdf_for_receipt(receipt_id)

    return ApprovePaymentResponse(
        payment=payment_resp,
        remaining_kurus=remaining,
        due_status=due_status,  # type: ignore[arg-type]
        receipt_id=receipt_id,
        receipt_no=receipt_no,
        pdf_status=pdf_status,
        verification_url=build_verify_url(v_token),
        verification_token=v_token,
    )


def reject_payment_request(
    actor: CurrentUser, request_id: int, reason: str
) -> PaymentRequestResponse:
    """Ödeme bildirimini zorunlu gerekçeyle reddeder; borç ve kasa değişmez."""
    cleaned_reason = reason.strip()
    if len(cleaned_reason) < 3:
        raise AppError(400, "REASON_REQUIRED", "Ret gerekçesi en az 3 karakter olmalıdır.")

    now = utc_now_iso()
    with db_session() as conn:
        with write_transaction(conn):
            req_row = conn.execute(
                "SELECT id, status FROM payment_requests WHERE id = ?", (request_id,)
            ).fetchone()
            if not req_row:
                raise AppError(404, "PAYMENT_REQUEST_NOT_FOUND", "Ödeme bildirimi bulunamadı.")
            if str(req_row["status"]) != "PENDING":
                raise AppError(
                    409,
                    "PAYMENT_REQUEST_ALREADY_REVIEWED",
                    "Bu ödeme bildirimi daha önce işleme alınmıştır.",
                )
            conn.execute(
                """
                UPDATE payment_requests
                SET status = 'REJECTED', reviewed_by = ?, reviewed_at = ?, rejection_reason = ?
                WHERE id = ?
                """,
                (actor.id, now, cleaned_reason, request_id),
            )
            write_audit_log(
                conn,
                actor.id,
                "PAYMENT_REQUEST_REJECTED",
                "payment_request",
                request_id,
                f"reason={cleaned_reason[:80]}",
            )

        updated = conn.execute(
            """
            SELECT pr.id, pr.due_id, d.apartment_id, b.name AS block_name,
                   a.number AS apartment_number, d.period, pr.resident_id,
                   u.ad_soyad AS resident_name, pr.amount_kurus, pr.reference,
                   pr.attachment_key, pr.status, pr.reviewed_by, pr.reviewed_at,
                   pr.rejection_reason, pr.created_at
            FROM payment_requests pr
            JOIN dues d ON d.id = pr.due_id
            JOIN apartments a ON a.id = d.apartment_id
            JOIN blocks b ON b.id = a.block_id
            JOIN users u ON u.id = pr.resident_id
            WHERE pr.id = ?
            """,
            (request_id,),
        ).fetchone()

    return PaymentRequestResponse(
        id=int(updated["id"]),
        due_id=int(updated["due_id"]),
        apartment_id=int(updated["apartment_id"]),
        block_name=str(updated["block_name"]),
        apartment_number=str(updated["apartment_number"]),
        period=str(updated["period"]),
        resident_id=int(updated["resident_id"]),
        resident_name=str(updated["resident_name"]),
        amount_kurus=int(updated["amount_kurus"]),
        reference=str(updated["reference"]),
        has_attachment=updated["attachment_key"] is not None,
        status=str(updated["status"]),
        reviewed_by=int(updated["reviewed_by"]),
        reviewed_at=str(updated["reviewed_at"]),
        rejection_reason=str(updated["rejection_reason"]),
        created_at=str(updated["created_at"]),
    )


def create_manual_payment(
    actor: CurrentUser, payload: ManualPaymentCreate
) -> ApprovePaymentResponse:
    """Yönetici tarafından doğrudan manuel tahsilat kaydı oluşturur (idempotency korumalı)."""
    paid_date = validate_iso_date(payload.paid_at[:10])

    with db_session() as conn:
        with write_transaction(conn):
            due_row = conn.execute(
                """
                SELECT d.period, b.name AS block_name, a.number AS apartment_number
                FROM dues d
                JOIN apartments a ON a.id = d.apartment_id
                JOIN blocks b ON b.id = a.block_id
                WHERE d.id = ?
                """,
                (payload.due_id,),
            ).fetchone()
            if not due_row:
                raise AppError(404, "DUE_NOT_FOUND", "Belirtilen aidat borcu bulunamadı.")

            desc = (
                f"{due_row['block_name']} Daire {due_row['apartment_number']} "
                f"{due_row['period']} manuel aidat tahsilatı"
            )
            payment_resp, remaining, due_status, receipt_id, receipt_no, v_token = (
                _record_payment_atomic(
                    conn,
                    actor=actor,
                    due_id=payload.due_id,
                    amount_kurus=payload.amount_kurus,
                    paid_at=paid_date,
                    idempotency_key=payload.idempotency_key,
                    request_id=None,
                    description=desc,
                    note=payload.note,
                )
            )

    pdf_status = try_generate_pdf_for_receipt(receipt_id)

    return ApprovePaymentResponse(
        payment=payment_resp,
        remaining_kurus=remaining,
        due_status=due_status,  # type: ignore[arg-type]
        receipt_id=receipt_id,
        receipt_no=receipt_no,
        pdf_status=pdf_status,
        verification_url=build_verify_url(v_token),
        verification_token=v_token,
    )


def list_payments(user: CurrentUser, due_id: int | None = None) -> list[PaymentResponse]:
    sql = """
        SELECT p.id, p.due_id, d.apartment_id, b.name AS block_name,
               a.number AS apartment_number, d.period, p.request_id,
               p.amount_kurus, p.paid_at, p.recorded_by,
               r.id AS receipt_id, r.receipt_no, p.created_at
        FROM payments p
        JOIN dues d ON d.id = p.due_id
        JOIN apartments a ON a.id = d.apartment_id
        JOIN blocks b ON b.id = a.block_id
        LEFT JOIN receipts r ON r.payment_id = p.id
        WHERE 1=1
    """
    params: list[Any] = []

    if due_id is not None:
        sql += " AND p.due_id = ?"
        params.append(due_id)

    if user.role == "RESIDENT":
        if not user.apartment_ids:
            return []
        placeholders = ",".join("?" for _ in user.apartment_ids)
        sql += f" AND d.apartment_id IN ({placeholders})"
        params.extend(user.apartment_ids)

    sql += " ORDER BY p.created_at DESC, p.id DESC"

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [
        PaymentResponse(
            id=int(r["id"]),
            due_id=int(r["due_id"]),
            apartment_id=int(r["apartment_id"]),
            block_name=str(r["block_name"]),
            apartment_number=str(r["apartment_number"]),
            period=str(r["period"]),
            request_id=int(r["request_id"]) if r["request_id"] is not None else None,
            amount_kurus=int(r["amount_kurus"]),
            paid_at=str(r["paid_at"]),
            recorded_by=int(r["recorded_by"]),
            receipt_id=int(r["receipt_id"]) if r["receipt_id"] is not None else None,
            receipt_no=str(r["receipt_no"]) if r["receipt_no"] is not None else None,
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Makbuz ve QR Doğrulama Servisleri
# ---------------------------------------------------------------------------

def get_receipt_metadata(user: CurrentUser, receipt_id: int) -> ReceiptResponse:
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT r.id, r.payment_id, r.receipt_no, r.verification_token,
                   r.verification_status, r.pdf_status, r.created_at,
                   p.amount_kurus, p.paid_at, d.period, d.apartment_id,
                   b.name AS block_name, a.number AS apartment_number
            FROM receipts r
            JOIN payments p ON p.id = r.payment_id
            JOIN dues d ON d.id = p.due_id
            JOIN apartments a ON a.id = d.apartment_id
            JOIN blocks b ON b.id = a.block_id
            WHERE r.id = ?
            """,
            (receipt_id,),
        ).fetchone()
        if not row:
            raise AppError(404, "RECEIPT_NOT_FOUND", "Makbuz bulunamadı.")
        ensure_apartment_access(user, int(row["apartment_id"]))

    token = str(row["verification_token"])
    return ReceiptResponse(
        id=int(row["id"]),
        payment_id=int(row["payment_id"]),
        receipt_no=str(row["receipt_no"]),
        verification_token=token,
        verification_url=build_verify_url(token),
        verification_status=str(row["verification_status"]),
        pdf_status=str(row["pdf_status"]),
        amount_kurus=int(row["amount_kurus"]),
        period=str(row["period"]),
        block_name=str(row["block_name"]),
        apartment_number=str(row["apartment_number"]),
        paid_at=str(row["paid_at"]),
        created_at=str(row["created_at"]),
    )


def get_receipt_pdf_path(user: CurrentUser, receipt_id: int) -> tuple[Path, str]:
    """Yetki kontrolü sonrası özel makbuz PDF yolunu ve indirme adını döndürür."""
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT r.id, r.receipt_no, r.pdf_status, r.file_key, d.apartment_id
            FROM receipts r
            JOIN payments p ON p.id = r.payment_id
            JOIN dues d ON d.id = p.due_id
            WHERE r.id = ?
            """,
            (receipt_id,),
        ).fetchone()
        if not row:
            raise AppError(404, "RECEIPT_NOT_FOUND", "Makbuz bulunamadı.")
        ensure_apartment_access(user, int(row["apartment_id"]))

    if str(row["pdf_status"]) != "READY" or not row["file_key"]:
        raise AppError(
            404,
            "RECEIPT_PDF_NOT_READY",
            "Makbuz PDF dosyası henüz hazır değil. Yönetici tarafından yeniden üretilebilir.",
        )

    settings = load_settings()
    path = safe_private_path(settings.private_files_dir, str(row["file_key"]))
    if not path.exists():
        raise AppError(404, "RECEIPT_PDF_NOT_FOUND", "Makbuz PDF dosyası sunucuda bulunamadı.")

    return path, f"{row['receipt_no']}.pdf"


def regenerate_receipt_pdf(actor: CurrentUser, receipt_id: int) -> ReceiptResponse:
    """Mevcut makbuz için PDF'i yeniden üretir; aynı seri no ve QR kodunu korur."""
    with db_session() as conn:
        exists = conn.execute("SELECT id FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
        if not exists:
            raise AppError(404, "RECEIPT_NOT_FOUND", "Makbuz bulunamadı.")

    try_generate_pdf_for_receipt(receipt_id)

    with db_session() as conn:
        with write_transaction(conn):
            write_audit_log(
                conn, actor.id, "RECEIPT_PDF_REGENERATED", "receipt", receipt_id, "regenerated"
            )

    return get_receipt_metadata(actor, receipt_id)


def verify_receipt_by_token(token: str) -> tuple[bool, str | None]:
    """Açık doğrulama servisi: yalnız geçerli ACTIVE makbuz için (True, receipt_no) döndürür.

    İptal edilmiş (REVOKED) veya bulunmayan kodlar için aynı şekilde (False, None) döner.
    Kişisel veya finansal bilgi döndürmez; doğrulama kodunu loglamaz.
    """
    cleaned = token.strip()
    if not cleaned or len(cleaned) > 128:
        return False, None

    with db_session() as conn:
        row = conn.execute(
            """
            SELECT receipt_no, verification_status
            FROM receipts
            WHERE verification_token = ?
            """,
            (cleaned,),
        ).fetchone()

    if not row or str(row["verification_status"]) != "ACTIVE":
        return False, None
    return True, str(row["receipt_no"])


# ---------------------------------------------------------------------------
# Gelir-Gider Defteri ve Finansal Raporlama
# ---------------------------------------------------------------------------

def create_transaction(actor: CurrentUser, payload: TransactionCreate) -> TransactionResponse:
    tx_date = validate_iso_date(payload.transaction_date)
    now = utc_now_iso()

    with db_session() as conn:
        with write_transaction(conn):
            cur = conn.execute(
                """
                INSERT INTO financial_transactions
                    (direction, category, amount_kurus, transaction_date, description, payment_id, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                (
                    payload.direction,
                    payload.category,
                    payload.amount_kurus,
                    tx_date,
                    payload.description,
                    actor.id,
                    now,
                ),
            )
            tx_id = int(cur.lastrowid)
            write_audit_log(
                conn,
                actor.id,
                "TRANSACTION_CREATED",
                "financial_transaction",
                tx_id,
                f"dir={payload.direction}, cat={payload.category}, amount={payload.amount_kurus}",
            )

    return TransactionResponse(
        id=tx_id,
        direction=payload.direction,
        category=payload.category,
        amount_kurus=payload.amount_kurus,
        transaction_date=tx_date,
        description=payload.description,
        payment_id=None,
        created_by=actor.id,
        created_at=now,
    )


def list_transactions(
    direction: str | None = None,
    category: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[TransactionResponse]:
    sql = """
        SELECT id, direction, category, amount_kurus, transaction_date,
               description, payment_id, created_by, created_at
        FROM financial_transactions
        WHERE 1=1
    """
    params: list[Any] = []

    if direction is not None:
        d_up = direction.strip().upper()
        if d_up not in ("INCOME", "EXPENSE"):
            raise AppError(400, "INVALID_DIRECTION", "İşlem yönü INCOME veya EXPENSE olmalıdır.")
        sql += " AND direction = ?"
        params.append(d_up)

    if category is not None and category.strip():
        sql += " AND LOWER(category) = LOWER(?)"
        params.append(category.strip())

    if date_from is not None:
        sql += " AND transaction_date >= ?"
        params.append(validate_iso_date(date_from))

    if date_to is not None:
        sql += " AND transaction_date <= ?"
        params.append(validate_iso_date(date_to))

    sql += " ORDER BY transaction_date DESC, id DESC"

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [
        TransactionResponse(
            id=int(r["id"]),
            direction=str(r["direction"]),
            category=str(r["category"]),
            amount_kurus=int(r["amount_kurus"]),
            transaction_date=str(r["transaction_date"]),
            description=str(r["description"]),
            payment_id=int(r["payment_id"]) if r["payment_id"] is not None else None,
            created_by=int(r["created_by"]),
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


def get_finance_summary(period: str | None = None) -> FinanceSummaryResponse:
    """Yönetici ve denetçi için kasa bakiyesi, aidat tahsilat oranı ve aylık karşılaştırma."""
    if period is not None:
        period = validate_period(period)

    with db_session() as conn:
        # 1. Kasa hareketleri (aidat tahakkuku kasa geliri değildir!)
        cash_row = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN direction = 'INCOME' THEN amount_kurus ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN direction = 'EXPENSE' THEN amount_kurus ELSE 0 END), 0) AS total_expense
            FROM financial_transactions
            """
        ).fetchone()
        total_income = int(cash_row["total_income"])
        total_expense = int(cash_row["total_expense"])
        net_cash = total_income - total_expense

        # 2. Dönem / genel aidat tahakkuk ve tahsilat metrikleri
        if period is not None:
            dues_row = conn.execute(
                "SELECT COALESCE(SUM(amount_kurus), 0) AS total_dues FROM dues WHERE period = ?",
                (period,),
            ).fetchone()
            coll_row = conn.execute(
                """
                SELECT COALESCE(SUM(p.amount_kurus), 0) AS collected
                FROM payments p
                JOIN dues d ON d.id = p.due_id
                WHERE d.period = ?
                """,
                (period,),
            ).fetchone()
        else:
            dues_row = conn.execute(
                "SELECT COALESCE(SUM(amount_kurus), 0) AS total_dues FROM dues"
            ).fetchone()
            coll_row = conn.execute(
                "SELECT COALESCE(SUM(amount_kurus), 0) AS collected FROM payments"
            ).fetchone()

        total_dues = int(dues_row["total_dues"])
        collected_dues = int(coll_row["collected"])
        remaining_debt = total_dues - collected_dues
        rate_percent, rate_display = calculate_collection_rate(collected_dues, total_dues)

        # 3. Bekleyen ödeme bildirimleri
        pending_count = int(
            conn.execute(
                "SELECT COUNT(*) AS cnt FROM payment_requests WHERE status = 'PENDING'"
            ).fetchone()["cnt"]
        )

        # 4. Aylık gelir-gider karşılaştırması (işlem tarihine göre)
        monthly_rows = conn.execute(
            """
            SELECT substr(transaction_date, 1, 7) AS month,
                   COALESCE(SUM(CASE WHEN direction = 'INCOME' THEN amount_kurus ELSE 0 END), 0) AS inc,
                   COALESCE(SUM(CASE WHEN direction = 'EXPENSE' THEN amount_kurus ELSE 0 END), 0) AS exp
            FROM financial_transactions
            GROUP BY substr(transaction_date, 1, 7)
            ORDER BY month ASC
            """
        ).fetchall()

    monthly = [
        MonthlyFinanceItem(
            month=str(r["month"]),
            income_kurus=int(r["inc"]),
            expense_kurus=int(r["exp"]),
            net_kurus=int(r["inc"]) - int(r["exp"]),
        )
        for r in monthly_rows
    ]

    return FinanceSummaryResponse(
        total_income_kurus=total_income,
        total_expense_kurus=total_expense,
        net_cash_kurus=net_cash,
        period=period,
        total_dues_kurus=total_dues,
        collected_dues_kurus=collected_dues,
        remaining_debt_kurus=remaining_debt,
        collection_rate_percent=rate_percent,
        collection_rate_display=rate_display,
        pending_payment_requests_count=pending_count,
        monthly_comparison=monthly,
    )


def get_resident_summary(user: CurrentUser) -> ResidentSummaryResponse:
    """Site sakininin yalnızca kendi aktif dairelerine ait kişisel finans özetini döndürür."""
    with db_session() as conn:
        apts = _fetch_accessible_apartments(conn, user.id)

    dues = list_dues(user)
    total_dues = sum(d.amount_kurus for d in dues)
    total_paid = sum(d.paid_kurus for d in dues)
    total_remaining = sum(d.remaining_kurus for d in dues)
    overdue_count = sum(1 for d in dues if d.status == "OVERDUE")

    pending_requests = list_payment_requests(user, status="PENDING")

    return ResidentSummaryResponse(
        total_dues_kurus=total_dues,
        total_paid_kurus=total_paid,
        total_remaining_kurus=total_remaining,
        overdue_count=overdue_count,
        pending_requests_count=len(pending_requests),
        apartments=apts,
    )
