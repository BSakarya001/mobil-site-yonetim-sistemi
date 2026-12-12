"""SQLite veritabanı bağlantı yönetimi, şema sürümü, idempotent demo seed ve yedekleme."""

from __future__ import annotations

import argparse
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.utils import load_settings, sanitize_log_detail, utc_now_iso

SCHEMA_VERSION = 1

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_soyad TEXT NOT NULL CHECK(length(trim(ad_soyad)) >= 2),
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('ADMIN', 'RESIDENT', 'AUDITOR')),
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK(length(trim(name)) >= 1),
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS apartments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    block_id INTEGER NOT NULL REFERENCES blocks(id) ON DELETE RESTRICT,
    number TEXT NOT NULL CHECK(length(trim(number)) >= 1),
    floor INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
    UNIQUE(block_id, number)
);

CREATE TABLE IF NOT EXISTS apartment_residents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    apartment_id INTEGER NOT NULL REFERENCES apartments(id) ON DELETE RESTRICT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    relation_type TEXT NOT NULL CHECK(relation_type IN ('OWNER', 'TENANT')),
    start_date TEXT NOT NULL,
    end_date TEXT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_active_apartment_resident
    ON apartment_residents(apartment_id, user_id, relation_type)
    WHERE end_date IS NULL;

CREATE TABLE IF NOT EXISTS dues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    apartment_id INTEGER NOT NULL REFERENCES apartments(id) ON DELETE RESTRICT,
    period TEXT NOT NULL CHECK(length(period) = 7),
    due_date TEXT NOT NULL CHECK(length(due_date) = 10),
    amount_kurus INTEGER NOT NULL CHECK(amount_kurus > 0),
    created_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL,
    UNIQUE(apartment_id, period)
);

CREATE TABLE IF NOT EXISTS payment_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    due_id INTEGER NOT NULL REFERENCES dues(id) ON DELETE RESTRICT,
    resident_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    amount_kurus INTEGER NOT NULL CHECK(amount_kurus > 0),
    reference TEXT NOT NULL CHECK(length(trim(reference)) >= 2),
    attachment_key TEXT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING', 'APPROVED', 'REJECTED')),
    reviewed_by INTEGER NULL REFERENCES users(id) ON DELETE RESTRICT,
    reviewed_at TEXT NULL,
    rejection_reason TEXT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    due_id INTEGER NOT NULL REFERENCES dues(id) ON DELETE RESTRICT,
    request_id INTEGER NULL UNIQUE REFERENCES payment_requests(id) ON DELETE RESTRICT,
    amount_kurus INTEGER NOT NULL CHECK(amount_kurus > 0),
    paid_at TEXT NOT NULL,
    recorded_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    idempotency_key TEXT NOT NULL UNIQUE,
    note TEXT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS financial_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    direction TEXT NOT NULL CHECK(direction IN ('INCOME', 'EXPENSE')),
    category TEXT NOT NULL CHECK(length(trim(category)) >= 2),
    amount_kurus INTEGER NOT NULL CHECK(amount_kurus > 0),
    transaction_date TEXT NOT NULL CHECK(length(transaction_date) = 10),
    description TEXT NOT NULL CHECK(length(trim(description)) >= 2),
    payment_id INTEGER NULL UNIQUE REFERENCES payments(id) ON DELETE RESTRICT,
    created_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS receipts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_id INTEGER NOT NULL UNIQUE REFERENCES payments(id) ON DELETE RESTRICT,
    receipt_no TEXT NOT NULL UNIQUE,
    verification_token TEXT NOT NULL UNIQUE,
    verification_status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(verification_status IN ('ACTIVE', 'REVOKED')),
    pdf_status TEXT NOT NULL DEFAULT 'PENDING' CHECK(pdf_status IN ('PENDING', 'READY', 'FAILED')),
    file_key TEXT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    apartment_id INTEGER NOT NULL REFERENCES apartments(id) ON DELETE RESTRICT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    category TEXT NOT NULL CHECK(length(trim(category)) >= 2),
    title TEXT NOT NULL CHECK(length(trim(title)) >= 2),
    description TEXT NOT NULL CHECK(length(trim(description)) >= 2),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')),
    admin_note TEXT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK(length(trim(title)) >= 2),
    content TEXT NOT NULL CHECK(length(trim(content)) >= 2),
    created_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER NULL REFERENCES users(id) ON DELETE RESTRICT,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id INTEGER NULL,
    detail TEXT NULL,
    created_at TEXT NOT NULL
);

-- Performans ve sorgu indeksleri
CREATE INDEX IF NOT EXISTS idx_apartments_block ON apartments(block_id);
CREATE INDEX IF NOT EXISTS idx_apt_residents_user ON apartment_residents(user_id);
CREATE INDEX IF NOT EXISTS idx_apt_residents_apt ON apartment_residents(apartment_id);
CREATE INDEX IF NOT EXISTS idx_dues_period ON dues(period);
CREATE INDEX IF NOT EXISTS idx_dues_apartment ON dues(apartment_id);
CREATE INDEX IF NOT EXISTS idx_payment_requests_due ON payment_requests(due_id);
CREATE INDEX IF NOT EXISTS idx_payment_requests_status ON payment_requests(status);
CREATE INDEX IF NOT EXISTS idx_payments_due ON payments(due_id);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON financial_transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_dir_cat ON financial_transactions(direction, category);
CREATE INDEX IF NOT EXISTS idx_receipts_token ON receipts(verification_token);
CREATE INDEX IF NOT EXISTS idx_tickets_apartment ON tickets(apartment_id);
CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON audit_logs(created_at);
"""


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Foreign key, busy_timeout ve WAL ayarlarıyla SQLite bağlantısı açar."""
    target = Path(db_path) if db_path is not None else load_settings().db_path
    target.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        str(target),
        timeout=10.0,
        isolation_level=None,  # Açık BEGIN IMMEDIATE / COMMIT / ROLLBACK kontrolü
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    if str(target) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
    return conn


@contextmanager
def db_session(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Salt okunur veya tekil işlemler için güvenli bağlantı bağlam yöneticisi."""
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def write_transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """BEGIN IMMEDIATE ile atomik yazma işlemi yürütür; hatada rollback uygular."""
    conn.execute("BEGIN IMMEDIATE;")
    try:
        yield conn
        conn.execute("COMMIT;")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK;")
        raise


def write_audit_log(
    conn: sqlite3.Connection,
    actor_id: int | None,
    action: str,
    target_type: str,
    target_id: int | None = None,
    detail: str | None = None,
) -> None:
    """Mevcut bağlantı/transaction içinde güvenli audit log kaydı yazar."""
    safe_detail = sanitize_log_detail(detail) if detail else None
    conn.execute(
        """
        INSERT INTO audit_logs (actor_id, action, target_type, target_id, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (actor_id, action, target_type, target_id, safe_detail, utc_now_iso()),
    )


def init_db(db_path: Path | str | None = None) -> int:
    """Veritabanı şemasını oluşturur ve PRAGMA user_version değerini döndürür."""
    with db_session(db_path) as conn:
        current_version = conn.execute("PRAGMA user_version;").fetchone()[0]
        conn.executescript(SCHEMA_SQL)
        if current_version < SCHEMA_VERSION:
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
            current_version = SCHEMA_VERSION
        return int(current_version)


def seed_demo_data(db_path: Path | str | None = None) -> dict[str, int]:
    """Tekrar çalıştırılabilir (idempotent) yapay demo verileri oluşturur.

    Gerçek kişisel veri içermez. Demo parolaları ortam değişkenlerinden okunur.
    """
    from src.security import hash_password

    init_db(db_path)

    admin_pw = os.getenv("DEMO_ADMIN_PASSWORD", "DemoAdmin123!")
    resident_pw = os.getenv("DEMO_RESIDENT_PASSWORD", "DemoSakin123!")
    auditor_pw = os.getenv("DEMO_AUDITOR_PASSWORD", "DemoDenetci123!")

    now = utc_now_iso()
    stats = {
        "users_created": 0,
        "blocks_created": 0,
        "apartments_created": 0,
        "relations_created": 0,
        "dues_created": 0,
        "transactions_created": 0,
        "announcements_created": 0,
    }

    with db_session(db_path) as conn:
        with write_transaction(conn):
            # 1. Kullanıcılar
            demo_users = [
                ("Yönetici Demo", "admin@ornek.site", admin_pw, "ADMIN"),
                ("Ayşe Demo", "sakin1@ornek.site", resident_pw, "RESIDENT"),
                ("Mehmet Demo", "sakin2@ornek.site", resident_pw, "RESIDENT"),
                ("Denetçi Demo", "denetci@ornek.site", auditor_pw, "AUDITOR"),
            ]
            user_ids: dict[str, int] = {}
            for ad_soyad, email, raw_pw, role in demo_users:
                row = conn.execute(
                    "SELECT id FROM users WHERE email = ?", (email,)
                ).fetchone()
                if row:
                    user_ids[email] = int(row["id"])
                else:
                    cur = conn.execute(
                        """
                        INSERT INTO users (ad_soyad, email, password_hash, role, active, created_at)
                        VALUES (?, ?, ?, ?, 1, ?)
                        """,
                        (ad_soyad, email, hash_password(raw_pw), role, now),
                    )
                    user_ids[email] = int(cur.lastrowid)
                    stats["users_created"] += 1

            admin_id = user_ids["admin@ornek.site"]

            # 2. Bloklar
            block_ids: dict[str, int] = {}
            for block_name in ("A Blok", "B Blok"):
                row = conn.execute(
                    "SELECT id FROM blocks WHERE name = ?", (block_name,)
                ).fetchone()
                if row:
                    block_ids[block_name] = int(row["id"])
                else:
                    cur = conn.execute(
                        "INSERT INTO blocks (name, active) VALUES (?, 1)",
                        (block_name,),
                    )
                    block_ids[block_name] = int(cur.lastrowid)
                    stats["blocks_created"] += 1

            # 3. Daireler
            demo_apartments = [
                ("A Blok", "1", 1),
                ("A Blok", "2", 1),
                ("B Blok", "1", 1),
                ("B Blok", "2", 2),
            ]
            apt_ids: dict[tuple[str, str], int] = {}
            for b_name, number, floor in demo_apartments:
                b_id = block_ids[b_name]
                row = conn.execute(
                    "SELECT id FROM apartments WHERE block_id = ? AND number = ?",
                    (b_id, number),
                ).fetchone()
                if row:
                    apt_ids[(b_name, number)] = int(row["id"])
                else:
                    cur = conn.execute(
                        "INSERT INTO apartments (block_id, number, floor, active) VALUES (?, ?, ?, 1)",
                        (b_id, number, floor),
                    )
                    apt_ids[(b_name, number)] = int(cur.lastrowid)
                    stats["apartments_created"] += 1

            # 4. Sakin ilişkileri
            demo_relations = [
                (apt_ids[("A Blok", "1")], user_ids["sakin1@ornek.site"], "OWNER", "2026-01-01"),
                (apt_ids[("A Blok", "2")], user_ids["sakin2@ornek.site"], "TENANT", "2026-02-01"),
            ]
            for apt_id, u_id, rel_type, start_date in demo_relations:
                row = conn.execute(
                    """
                    SELECT id FROM apartment_residents
                    WHERE apartment_id = ? AND user_id = ? AND relation_type = ? AND end_date IS NULL
                    """,
                    (apt_id, u_id, rel_type),
                ).fetchone()
                if not row:
                    conn.execute(
                        """
                        INSERT INTO apartment_residents (apartment_id, user_id, relation_type, start_date, end_date)
                        VALUES (?, ?, ?, ?, NULL)
                        """,
                        (apt_id, u_id, rel_type, start_date),
                    )
                    stats["relations_created"] += 1

            # 5. Örnek aidat tahakkukları (1.500,00 TL = 150000 kuruş)
            demo_periods = [
                ("2026-11", "2026-11-10", 150000),
                ("2026-12", "2026-12-25", 150000),
            ]
            for period, due_date, amount_kurus in demo_periods:
                for apt_id in apt_ids.values():
                    row = conn.execute(
                        "SELECT id FROM dues WHERE apartment_id = ? AND period = ?",
                        (apt_id, period),
                    ).fetchone()
                    if not row:
                        conn.execute(
                            """
                            INSERT INTO dues (apartment_id, period, due_date, amount_kurus, created_by, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (apt_id, period, due_date, amount_kurus, admin_id, now),
                        )
                        stats["dues_created"] += 1

            # 6. Örnek kasa hareketleri (idempotent kontrol ile)
            demo_txs = [
                ("INCOME", "Açılış Bakiyesi", 1000000, "2026-11-01", "Demo kasa açılış bakiyesi"),
                ("EXPENSE", "Elektrik", 185000, "2026-11-15", "Ortak alan elektrik faturası (Demo)"),
                ("EXPENSE", "Temizlik", 120000, "2026-11-20", "Blok temizlik hizmeti (Demo)"),
            ]
            for direction, category, amount_kurus, tx_date, desc in demo_txs:
                row = conn.execute(
                    """
                    SELECT id FROM financial_transactions
                    WHERE direction = ? AND category = ? AND transaction_date = ? AND description = ?
                    """,
                    (direction, category, tx_date, desc),
                ).fetchone()
                if not row:
                    conn.execute(
                        """
                        INSERT INTO financial_transactions
                            (direction, category, amount_kurus, transaction_date, description, payment_id, created_by, created_at)
                        VALUES (?, ?, ?, ?, ?, NULL, ?, ?)
                        """,
                        (direction, category, amount_kurus, tx_date, desc, admin_id, now),
                    )
                    stats["transactions_created"] += 1

            # 7. Örnek duyuru
            demo_ann_title = "Hoş Geldiniz — Mobil Site Yönetim Sistemi (Demo)"
            row = conn.execute(
                "SELECT id FROM announcements WHERE title = ?", (demo_ann_title,)
            ).fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO announcements (title, content, created_by, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        demo_ann_title,
                        "Bu sistem akademik demo amaçlı yapay verilerle hazırlanmıştır.",
                        admin_id,
                        now,
                    ),
                )
                stats["announcements_created"] += 1

            write_audit_log(
                conn,
                actor_id=admin_id,
                action="DEMO_SEED_EXECUTED",
                target_type="system",
                detail=f"users={stats['users_created']}, dues={stats['dues_created']}",
            )

    return stats


def backup_database(
    source_db_path: Path | str | None = None,
    backup_path: Path | str | None = None,
) -> Path:
    """SQLite Online Backup API ile WAL-uyumlu tutarlı veritabanı yedeği alır."""
    settings = load_settings()
    src_path = Path(source_db_path) if source_db_path is not None else settings.db_path
    if not src_path.exists():
        raise FileNotFoundError(f"Kaynak veritabanı bulunamadı: {src_path}")

    if backup_path is None:
        stamp = utc_now_iso().replace(":", "-").replace("Z", "")
        dest_path = settings.backup_dir / f"site_yonetim_backup_{stamp}.db"
    else:
        dest_path = Path(backup_path)

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_path.exists():
        dest_path.unlink()

    src_conn = sqlite3.connect(str(src_path), timeout=10.0)
    dst_conn = sqlite3.connect(str(dest_path), timeout=10.0)
    try:
        src_conn.backup(dst_conn)
        dst_conn.commit()
    finally:
        dst_conn.close()
        src_conn.close()

    return dest_path


def restore_database(backup_path: Path | str, target_db_path: Path | str | None = None) -> Path:
    """Yedek dosyasının bütünlüğünü doğruladıktan sonra hedef veritabanına geri yükler."""
    settings = load_settings()
    src_backup = Path(backup_path)
    if not src_backup.exists():
        raise FileNotFoundError(f"Yedek dosyası bulunamadı: {src_backup}")

    # Önce yedeğin SQLite bütünlüğünü doğrula
    check_conn = sqlite3.connect(str(src_backup), timeout=10.0)
    try:
        result = check_conn.execute("PRAGMA integrity_check;").fetchone()
        if not result or result[0] != "ok":
            raise ValueError("Yedek veritabanı bütünlük kontrolünden geçemedi.")
    finally:
        check_conn.close()

    dest_path = Path(target_db_path) if target_db_path is not None else settings.db_path
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    src_conn = sqlite3.connect(str(src_backup), timeout=10.0)
    dst_conn = sqlite3.connect(str(dest_path), timeout=10.0)
    try:
        src_conn.backup(dst_conn)
        dst_conn.commit()
    finally:
        dst_conn.close()
        src_conn.close()

    return dest_path


def _cli() -> None:
    parser = argparse.ArgumentParser(
        description="Mobil Site Yönetim Sistemi — Veritabanı Yönetim Aracı"
    )
    parser.add_argument("--init-only", action="store_true", help="Yalnızca tabloları oluşturur.")
    parser.add_argument(
        "--init-demo", action="store_true", help="Tabloları oluşturur ve idempotent demo verisi ekler."
    )
    parser.add_argument("--backup", type=str, default=None, help="Belirtilen yola yedek alır.")
    parser.add_argument("--restore", type=str, default=None, help="Belirtilen yedekten geri yükler.")
    args = parser.parse_args()

    if args.init_demo:
        stats = seed_demo_data()
        print(f"Veritabanı ve demo veriler hazırlandı (şema v{SCHEMA_VERSION}): {stats}")
    elif args.init_only:
        ver = init_db()
        print(f"Veritabanı şeması hazırlandı (şema v{ver}).")
    elif args.backup:
        out = backup_database(backup_path=args.backup)
        print(f"Yedek başarıyla oluşturuldu: {out}")
    elif args.restore:
        out = restore_database(backup_path=args.restore)
        print(f"Veritabanı başarıyla geri yüklendi: {out}")
    else:
        parser.print_help()


if __name__ == "__main__":
    _cli()
