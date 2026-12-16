"""Arıza/talep ve duyuru API router'ı (Geliştirici B — İletişim Modülü).

Geliştirici A'nın `src/api.py` uygulaması açılırken bu modüldeki `router` nesnesini
otomatik olarak `/api/v1` ön ekiyle bağlar.

Uç noktalar:
- `GET /api/v1/tickets` (ADMIN, RESIDENT)
- `POST /api/v1/tickets` (RESIDENT)
- `PATCH /api/v1/tickets/{ticket_id}` (ADMIN)
- `GET /api/v1/announcements` (ADMIN, RESIDENT, AUDITOR)
- `POST /api/v1/announcements` (ADMIN)
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Iterator, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, StrictInt

try:
    from src.db import db_session, write_audit_log, write_transaction
    from src.security import CurrentUser, ensure_apartment_access, require_roles
    from src.utils import AppError, utc_now_iso

    _USING_BACKEND_INTEGRATION = True
except ImportError:
    _USING_BACKEND_INTEGRATION = False

    class AppError(Exception):  # type: ignore[no-redef]
        """Backend henüz birleştirilmediğinde tekil testler için uyumlu hata sınıfı."""

        def __init__(self, status_code: int, code: str, message: str) -> None:
            super().__init__(message)
            self.status_code = status_code
            self.code = code
            self.message = message

        def to_detail(self) -> dict[str, str]:
            return {"code": self.code, "message": self.message}

    @dataclass(frozen=True)
    class CurrentUser:  # type: ignore[no-redef]
        id: int
        ad_soyad: str
        email: str
        role: str
        active: bool
        apartment_ids: tuple[int, ...] = ()

    def utc_now_iso() -> str:  # type: ignore[no-redef]
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    @contextmanager
    def db_session(_db_path=None) -> Iterator[sqlite3.Connection]:  # type: ignore[no-redef]
        raise AppError(
            503,
            "DB_NOT_CONFIGURED",
            "Veritabanı katmanı (src/db.py) henüz bu dalda bağlı değil.",
        )
        yield  # pragma: no cover

    @contextmanager
    def write_transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:  # type: ignore[no-redef]
        conn.execute("BEGIN IMMEDIATE;")
        try:
            yield conn
            conn.execute("COMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise

    def write_audit_log(  # type: ignore[no-redef]
        conn: sqlite3.Connection,
        actor_id: int | None,
        action: str,
        target_type: str,
        target_id: int | None = None,
        detail: str | None = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO audit_logs (actor_id, action, target_type, target_id, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (actor_id, action, target_type, target_id, detail, utc_now_iso()),
        )

    def _fallback_current_user() -> CurrentUser:
        raise AppError(401, "AUTH_REQUIRED", "Bu işlem için oturum açmanız gerekir.")

    def require_roles(*allowed_roles: str) -> Callable[..., CurrentUser]:  # type: ignore[no-redef]
        allowed_set = set(allowed_roles)

        def _dependency(user: CurrentUser = Depends(_fallback_current_user)) -> CurrentUser:
            if user.role not in allowed_set:
                raise AppError(403, "FORBIDDEN", "Bu işlem için yetkiniz bulunmamaktadır.")
            return user

        return _dependency

    def ensure_apartment_access(user: CurrentUser, apartment_id: int) -> None:  # type: ignore[no-redef]
        if user.role == "RESIDENT" and apartment_id not in user.apartment_ids:
            raise AppError(404, "RESOURCE_NOT_FOUND", "İstenen kayıt bulunamadı.")


VALID_TICKET_STATUSES = {"OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"}


class _StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TicketCreate(_StrictInput):
    """Site sakininin yeni arıza/şikâyet talebi oluşturma şeması."""

    apartment_id: StrictInt | None = Field(default=None, gt=0)
    category: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=2, max_length=1000)


class TicketUpdate(_StrictInput):
    """Yöneticinin talep durumunu ve notunu güncelleme şeması."""

    status: Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"] | None = None
    admin_note: str | None = Field(default=None, max_length=1000)


class TicketResponse(BaseModel):
    id: int
    apartment_id: int
    block_name: str
    apartment_number: str
    user_id: int
    resident_name: str
    category: str
    title: str
    description: str
    status: Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"]
    admin_note: str | None
    created_at: str
    updated_at: str


class AnnouncementCreate(_StrictInput):
    """Yöneticinin yeni site duyurusu oluşturma şeması."""

    title: str = Field(min_length=2, max_length=160)
    content: str = Field(min_length=2, max_length=2000)


class AnnouncementResponse(BaseModel):
    id: int
    title: str
    content: str
    created_by: int
    created_by_name: str
    created_at: str


router = APIRouter(tags=["İletişim"])


def _row_to_ticket(row: sqlite3.Row) -> TicketResponse:
    return TicketResponse(
        id=int(row["id"]),
        apartment_id=int(row["apartment_id"]),
        block_name=str(row["block_name"]),
        apartment_number=str(row["apartment_number"]),
        user_id=int(row["user_id"]),
        resident_name=str(row["resident_name"]),
        category=str(row["category"]),
        title=str(row["title"]),
        description=str(row["description"]),
        status=str(row["status"]),  # type: ignore[arg-type]
        admin_note=str(row["admin_note"]) if row["admin_note"] is not None else None,
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )


def _fetch_ticket_by_id(conn: sqlite3.Connection, ticket_id: int) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT
            t.id,
            t.apartment_id,
            b.name AS block_name,
            a.number AS apartment_number,
            t.user_id,
            u.ad_soyad AS resident_name,
            t.category,
            t.title,
            t.description,
            t.status,
            t.admin_note,
            t.created_at,
            t.updated_at
        FROM tickets t
        JOIN apartments a ON a.id = t.apartment_id
        JOIN blocks b ON b.id = a.block_id
        JOIN users u ON u.id = t.user_id
        WHERE t.id = ?
        """,
        (ticket_id,),
    ).fetchone()


@router.get(
    "/tickets",
    response_model=list[TicketResponse],
    summary="Arıza ve talep kayıtlarını listele",
)
def list_tickets(
    status: str | None = Query(default=None),
    user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT")),
) -> list[TicketResponse]:
    """Yönetici tüm talepleri, site sakini yalnızca kendi aktif dairelerine ait talepleri görür."""
    status_filter: str | None = None
    if status is not None and status.strip():
        status_filter = status.strip().upper()
        if status_filter not in VALID_TICKET_STATUSES:
            raise AppError(
                400,
                "INVALID_TICKET_STATUS",
                "Geçersiz talep durumu. İzinli değerler: OPEN, IN_PROGRESS, RESOLVED, CLOSED.",
            )

    with db_session() as conn:
        clauses: list[str] = []
        params: list[object] = []

        if user.role == "RESIDENT":
            if not user.apartment_ids:
                return []
            placeholders = ",".join("?" for _ in user.apartment_ids)
            clauses.append(f"t.user_id = ? AND t.apartment_id IN ({placeholders})")
            params.append(user.id)
            params.extend(user.apartment_ids)

        if status_filter is not None:
            clauses.append("t.status = ?")
            params.append(status_filter)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"""
            SELECT
                t.id,
                t.apartment_id,
                b.name AS block_name,
                a.number AS apartment_number,
                t.user_id,
                u.ad_soyad AS resident_name,
                t.category,
                t.title,
                t.description,
                t.status,
                t.admin_note,
                t.created_at,
                t.updated_at
            FROM tickets t
            JOIN apartments a ON a.id = t.apartment_id
            JOIN blocks b ON b.id = a.block_id
            JOIN users u ON u.id = t.user_id
            {where_sql}
            ORDER BY t.created_at DESC, t.id DESC
            """,
            params,
        ).fetchall()

    return [_row_to_ticket(row) for row in rows]


@router.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=201,
    summary="Yeni arıza veya şikâyet talebi oluştur",
)
def create_ticket(
    payload: TicketCreate,
    resident: CurrentUser = Depends(require_roles("RESIDENT")),
) -> TicketResponse:
    """Site sakini yalnızca kendi aktif dairesi için yeni arıza/talep açabilir."""
    if payload.apartment_id is None:
        if not resident.apartment_ids:
            raise AppError(
                400,
                "NO_ACTIVE_APARTMENT",
                "Talep oluşturmak için aktif bir daire kaydınız bulunmalıdır.",
            )
        target_apartment_id = resident.apartment_ids[0]
    else:
        target_apartment_id = int(payload.apartment_id)
        ensure_apartment_access(resident, target_apartment_id)

    now = utc_now_iso()
    with db_session() as conn:
        with write_transaction(conn):
            apt_exists = conn.execute(
                "SELECT id FROM apartments WHERE id = ?",
                (target_apartment_id,),
            ).fetchone()
            if not apt_exists:
                raise AppError(404, "RESOURCE_NOT_FOUND", "Daire kaydı bulunamadı.")

            cur = conn.execute(
                """
                INSERT INTO tickets (
                    apartment_id, user_id, category, title, description,
                    status, admin_note, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 'OPEN', NULL, ?, ?)
                """,
                (
                    target_apartment_id,
                    resident.id,
                    payload.category,
                    payload.title,
                    payload.description,
                    now,
                    now,
                ),
            )
            ticket_id = int(cur.lastrowid)
            write_audit_log(
                conn,
                actor_id=resident.id,
                action="TICKET_CREATED",
                target_type="ticket",
                target_id=ticket_id,
                detail=f"apartment_id={target_apartment_id}; category={payload.category}",
            )

        row = _fetch_ticket_by_id(conn, ticket_id)

    assert row is not None
    return _row_to_ticket(row)


@router.patch(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    summary="Arıza/talep durumunu ve yönetici notunu güncelle",
)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    admin: CurrentUser = Depends(require_roles("ADMIN")),
) -> TicketResponse:
    """Yalnızca yönetici talep durumunu ve yönetici notunu güncelleyebilir."""
    if payload.status is None and payload.admin_note is None:
        raise AppError(
            400,
            "EMPTY_UPDATE",
            "Güncelleme için en az bir alan (status veya admin_note) gönderilmelidir.",
        )

    now = utc_now_iso()
    with db_session() as conn:
        with write_transaction(conn):
            existing = conn.execute(
                "SELECT id, status, admin_note FROM tickets WHERE id = ?",
                (ticket_id,),
            ).fetchone()
            if not existing:
                raise AppError(404, "TICKET_NOT_FOUND", "Arıza/talep kaydı bulunamadı.")

            new_status = payload.status if payload.status is not None else str(existing["status"])
            new_note = (
                payload.admin_note
                if payload.admin_note is not None
                else (str(existing["admin_note"]) if existing["admin_note"] is not None else None)
            )

            conn.execute(
                """
                UPDATE tickets
                SET status = ?, admin_note = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_status, new_note, now, ticket_id),
            )
            write_audit_log(
                conn,
                actor_id=admin.id,
                action="TICKET_UPDATED",
                target_type="ticket",
                target_id=ticket_id,
                detail=f"status={new_status}",
            )

        row = _fetch_ticket_by_id(conn, ticket_id)

    assert row is not None
    return _row_to_ticket(row)


@router.get(
    "/announcements",
    response_model=list[AnnouncementResponse],
    summary="Site duyurularını listele",
)
def list_announcements(
    _user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT", "AUDITOR")),
) -> list[AnnouncementResponse]:
    """Giriş yapmış tüm roller (Yönetici, Sakin, Denetçi) duyuruları okuyabilir."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                an.id,
                an.title,
                an.content,
                an.created_by,
                u.ad_soyad AS created_by_name,
                an.created_at
            FROM announcements an
            JOIN users u ON u.id = an.created_by
            ORDER BY an.created_at DESC, an.id DESC
            """
        ).fetchall()

    return [
        AnnouncementResponse(
            id=int(row["id"]),
            title=str(row["title"]),
            content=str(row["content"]),
            created_by=int(row["created_by"]),
            created_by_name=str(row["created_by_name"]),
            created_at=str(row["created_at"]),
        )
        for row in rows
    ]


@router.post(
    "/announcements",
    response_model=AnnouncementResponse,
    status_code=201,
    summary="Yeni site duyurusu yayınla",
)
def create_announcement(
    payload: AnnouncementCreate,
    admin: CurrentUser = Depends(require_roles("ADMIN")),
) -> AnnouncementResponse:
    """Yalnızca site yöneticisi yeni duyuru yayınlayabilir."""
    now = utc_now_iso()
    with db_session() as conn:
        with write_transaction(conn):
            cur = conn.execute(
                """
                INSERT INTO announcements (title, content, created_by, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (payload.title, payload.content, admin.id, now),
            )
            ann_id = int(cur.lastrowid)
            write_audit_log(
                conn,
                actor_id=admin.id,
                action="ANNOUNCEMENT_CREATED",
                target_type="announcement",
                target_id=ann_id,
                detail=f"title={payload.title[:60]}",
            )

        row = conn.execute(
            """
            SELECT
                an.id,
                an.title,
                an.content,
                an.created_by,
                u.ad_soyad AS created_by_name,
                an.created_at
            FROM announcements an
            JOIN users u ON u.id = an.created_by
            WHERE an.id = ?
            """,
            (ann_id,),
        ).fetchone()

    assert row is not None
    return AnnouncementResponse(
        id=int(row["id"]),
        title=str(row["title"]),
        content=str(row["content"]),
        created_by=int(row["created_by"]),
        created_by_name=str(row["created_by_name"]),
        created_at=str(row["created_at"]),
    )
