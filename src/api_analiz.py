"""Yöneticiye özel blok bazlı aidat analizi ve ayrıntılı borç takibi API router'ı (Geliştirici B).

Sadece `ADMIN` rolüne açık salt okunur analiz uç noktasını sağlar:
- `GET /api/v1/admin/analytics/dues`

Tasarım ilkeleri:
- Mevcut veritabanı şemasına (`src/db.py`) ve mevcut API uç noktalarına dokunmaz.
- Ortak site giderleri (`financial_transactions`) bloklara dağıtılmaz (`block_expense_supported=False`).
- Tüm tutarlar tam sayı kuruş (`int`), oranlar `Decimal` ile hesaplanır.
- Ödeme toplamları (`payments`) ve aktif sakinler (`apartment_residents`) ayrı alt sorgularda
  gruplandığı için birden fazla sakin veya çoklu kısmi ödemede çift sayım oluşmaz.
- Vadesi geçmiş olma (`is_overdue`) ile ödeme seviyesi (`payment_tier`: `FULL`/`PARTIAL`/`NONE`)
  birbirinden bağımsız olarak hesaplanır ve raporlanır.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from src.db import db_session
from src.security import CurrentUser, require_roles
from src.services import compute_due_status
from src.utils import (
    AppError,
    calculate_collection_rate,
    site_today_iso,
    validate_period,
)

router = APIRouter(tags=["Yönetici Analiz"])

_TR_LOWER_MAP = str.maketrans({"İ": "i", "I": "ı", "Ş": "ş", "Ğ": "ğ", "Ü": "ü", "Ö": "ö", "Ç": "ç"})


def _tr_lower(text: str) -> str:
    """Türkçe karakter duyarlı küçük harf dönüşümü."""
    return text.translate(_TR_LOWER_MAP).lower()


# ---------------------------------------------------------------------------
# Yanıt Şemaları (Yalnızca Yönetici Analiz Uç Noktası)
# ---------------------------------------------------------------------------

class SiteDuesAnalyticsSummary(BaseModel):
    total_dues_kurus: int
    collected_dues_kurus: int
    remaining_debt_kurus: int
    collection_rate_percent: str | None
    collection_rate_display: str
    total_blocks_count: int
    billed_apartments_count: int
    paid_apartments_count: int
    partial_apartments_count: int
    unpaid_apartments_count: int
    overdue_apartments_count: int
    dues_record_count: int


class BlockDuesAnalyticsItem(BaseModel):
    block_id: int
    block_name: str
    active: bool
    active_apartments_count: int
    billed_apartments_count: int
    total_dues_kurus: int
    collected_kurus: int
    remaining_kurus: int
    collection_rate_percent: str | None
    collection_rate_display: str
    paid_apartments_count: int
    partial_apartments_count: int
    unpaid_apartments_count: int
    overdue_apartments_count: int
    dues_record_count: int


class DueDetailAnalyticsItem(BaseModel):
    due_id: int
    block_id: int
    block_name: str
    apartment_id: int
    apartment_number: str
    floor: int
    resident_names: str
    resident_list: list[str]
    period: str
    due_date: str
    amount_kurus: int
    paid_kurus: int
    remaining_kurus: int
    status: Literal["PAID", "OVERDUE", "PARTIAL", "UNPAID"]
    payment_tier: Literal["FULL", "PARTIAL", "NONE"]
    is_overdue: bool


class AdminDuesAnalyticsResponse(BaseModel):
    period: str | None
    selected_block_id: int | None
    available_periods: list[str]
    block_expense_supported: bool = False
    site_summary: SiteDuesAnalyticsSummary
    blocks: list[BlockDuesAnalyticsItem]
    records_total: int
    limit: int
    offset: int
    records: list[DueDetailAnalyticsItem]


# ---------------------------------------------------------------------------
# İş Mantığı
# ---------------------------------------------------------------------------

def _compute_payment_tier(amount_kurus: int, paid_kurus: int) -> Literal["FULL", "PARTIAL", "NONE"]:
    remaining = amount_kurus - paid_kurus
    if remaining <= 0:
        return "FULL"
    if paid_kurus > 0:
        return "PARTIAL"
    return "NONE"


def get_admin_dues_analytics(
    *,
    period: str | None = None,
    block_id: int | None = None,
    payment_tier: str | None = None,
    overdue_only: bool = False,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
    today_iso: str | None = None,
) -> AdminDuesAnalyticsResponse:
    """Blok bazlı aidat özetlerini ve filtrelenmiş kişi/daire borç listesini hesaplar."""
    clean_period: str | None = validate_period(period) if period is not None and period.strip() else None

    clean_tier: str | None = None
    if payment_tier is not None and payment_tier.strip():
        clean_tier = payment_tier.strip().upper()
        if clean_tier not in ("FULL", "PARTIAL", "NONE"):
            raise AppError(
                400,
                "INVALID_PAYMENT_TIER",
                "Ödeme seviyesi FULL, PARTIAL veya NONE olmalıdır.",
            )

    clean_status: str | None = None
    if status is not None and status.strip():
        clean_status = status.strip().upper()
        if clean_status not in ("PAID", "PARTIAL", "UNPAID", "OVERDUE"):
            raise AppError(
                400,
                "INVALID_STATUS",
                "Ödeme durumu PAID, PARTIAL, UNPAID veya OVERDUE olmalıdır.",
            )

    clean_search = _tr_lower(search.strip()) if search and search.strip() else None
    ref_today = today_iso or site_today_iso()

    with db_session() as conn:
        # 1. Mevcut tüm dönemler (yeni -> eski)
        period_rows = conn.execute(
            "SELECT DISTINCT period FROM dues ORDER BY period DESC"
        ).fetchall()
        available_periods = [str(r["period"]) for r in period_rows]

        # 2. Tüm bloklar ve blok başına aktif daire sayısı
        block_rows = conn.execute(
            """
            SELECT b.id, b.name, b.active,
                   COALESCE(SUM(CASE WHEN a.active = 1 THEN 1 ELSE 0 END), 0) AS active_apt_count
            FROM blocks b
            LEFT JOIN apartments a ON a.block_id = b.id
            GROUP BY b.id
            ORDER BY b.name ASC, b.id ASC
            """
        ).fetchall()

        # 3. Aktif daire-sakin ilişkileri (ayrı sorgu: borç/ödeme çift sayımını sıfırlar)
        resident_rows = conn.execute(
            """
            SELECT ar.apartment_id, u.ad_soyad, ar.relation_type
            FROM apartment_residents ar
            JOIN users u ON u.id = ar.user_id
            WHERE ar.end_date IS NULL
            ORDER BY ar.apartment_id ASC,
                     CASE ar.relation_type WHEN 'OWNER' THEN 0 ELSE 1 END,
                     ar.id ASC
            """
        ).fetchall()

        apt_residents: dict[int, list[str]] = defaultdict(list)
        for rr in resident_rows:
            apt_id = int(rr["apartment_id"])
            full_name = str(rr["ad_soyad"]).strip()
            if full_name and full_name not in apt_residents[apt_id]:
                apt_residents[apt_id].append(full_name)

        # 4. Seçili dönemdeki (veya tüm dönemlerdeki) borçlar + due_id bazlı ön-toplanmış ödemeler
        dues_sql = """
            SELECT d.id AS due_id,
                   d.apartment_id,
                   a.block_id,
                   b.name AS block_name,
                   a.number AS apartment_number,
                   a.floor AS floor,
                   d.period,
                   d.due_date,
                   d.amount_kurus,
                   COALESCE(p_sum.paid_kurus, 0) AS paid_kurus
            FROM dues d
            JOIN apartments a ON a.id = d.apartment_id
            JOIN blocks b ON b.id = a.block_id
            LEFT JOIN (
                SELECT due_id, COALESCE(SUM(amount_kurus), 0) AS paid_kurus
                FROM payments
                GROUP BY due_id
            ) p_sum ON p_sum.due_id = d.id
            WHERE 1=1
        """
        dues_params: list[Any] = []
        if clean_period is not None:
            dues_sql += " AND d.period = ?"
            dues_params.append(clean_period)

        dues_sql += """
            ORDER BY d.period DESC,
                     b.name ASC,
                     CASE
                         WHEN a.number GLOB '[0-9]*' THEN CAST(a.number AS INTEGER)
                         ELSE 999999
                     END ASC,
                     a.number ASC,
                     d.id ASC
        """
        due_rows = conn.execute(dues_sql, dues_params).fetchall()

    # Tüm borç kayıtlarını zenginleştir (blok karşılaştırması seçili block_id'den bağımsızdır!)
    all_records: list[DueDetailAnalyticsItem] = []

    # Blok bazlı finansal ve tekil daire bazlı sayaç yapıları
    block_totals: dict[int, dict[str, int]] = defaultdict(
        lambda: {"dues": 0, "paid": 0, "records": 0}
    )
    # (block_id, apartment_id) -> {"dues": int, "paid": int, "overdue": bool}
    block_apt_agg: dict[int, dict[int, dict[str, Any]]] = defaultdict(dict)

    for r in due_rows:
        due_id = int(r["due_id"])
        apt_id = int(r["apartment_id"])
        b_id = int(r["block_id"])
        b_name = str(r["block_name"])
        apt_no = str(r["apartment_number"])
        floor_no = int(r["floor"])
        per = str(r["period"])
        due_dt = str(r["due_date"])
        amount = int(r["amount_kurus"])
        paid = int(r["paid_kurus"])
        remaining = amount - paid

        due_status = compute_due_status(amount, paid, due_dt, ref_today)
        tier = _compute_payment_tier(amount, paid)
        is_overdue = remaining > 0 and due_dt < ref_today

        res_list = list(apt_residents.get(apt_id, []))
        res_names = ", ".join(res_list) if res_list else "Atanmamış"

        item = DueDetailAnalyticsItem(
            due_id=due_id,
            block_id=b_id,
            block_name=b_name,
            apartment_id=apt_id,
            apartment_number=apt_no,
            floor=floor_no,
            resident_names=res_names,
            resident_list=res_list,
            period=per,
            due_date=due_dt,
            amount_kurus=amount,
            paid_kurus=paid,
            remaining_kurus=remaining,
            status=due_status,  # type: ignore[arg-type]
            payment_tier=tier,
            is_overdue=is_overdue,
        )
        all_records.append(item)

        bt = block_totals[b_id]
        bt["dues"] += amount
        bt["paid"] += paid
        bt["records"] += 1

        apt_entry = block_apt_agg[b_id].get(apt_id)
        if apt_entry is None:
            apt_entry = {"dues": 0, "paid": 0, "overdue": False}
            block_apt_agg[b_id][apt_id] = apt_entry
        apt_entry["dues"] += amount
        apt_entry["paid"] += paid
        if is_overdue:
            apt_entry["overdue"] = True

    # Blok karşılaştırma listesi (aktif blokların tümü + borcu olan pasif bloklar)
    blocks_out: list[BlockDuesAnalyticsItem] = []
    site_total_dues = 0
    site_total_paid = 0
    site_billed_apts = 0
    site_paid_apts = 0
    site_partial_apts = 0
    site_unpaid_apts = 0
    site_overdue_apts = 0
    site_record_count = 0

    for br in block_rows:
        b_id = int(br["id"])
        b_active = bool(br["active"])
        bt = block_totals.get(b_id)
        if not b_active and (bt is None or bt["records"] == 0):
            continue

        b_dues = bt["dues"] if bt else 0
        b_paid = bt["paid"] if bt else 0
        b_rem = b_dues - b_paid
        b_recs = bt["records"] if bt else 0
        rate_pct, rate_disp = calculate_collection_rate(b_paid, b_dues)

        apt_map = block_apt_agg.get(b_id, {})
        b_paid_apts = 0
        b_partial_apts = 0
        b_unpaid_apts = 0
        b_overdue_apts = 0
        for agg in apt_map.values():
            apt_tier = _compute_payment_tier(int(agg["dues"]), int(agg["paid"]))
            if apt_tier == "FULL":
                b_paid_apts += 1
            elif apt_tier == "PARTIAL":
                b_partial_apts += 1
            else:
                b_unpaid_apts += 1
            if agg["overdue"]:
                b_overdue_apts += 1

        b_billed = len(apt_map)
        blocks_out.append(
            BlockDuesAnalyticsItem(
                block_id=b_id,
                block_name=str(br["name"]),
                active=b_active,
                active_apartments_count=int(br["active_apt_count"]),
                billed_apartments_count=b_billed,
                total_dues_kurus=b_dues,
                collected_kurus=b_paid,
                remaining_kurus=b_rem,
                collection_rate_percent=rate_pct,
                collection_rate_display=rate_disp,
                paid_apartments_count=b_paid_apts,
                partial_apartments_count=b_partial_apts,
                unpaid_apartments_count=b_unpaid_apts,
                overdue_apartments_count=b_overdue_apts,
                dues_record_count=b_recs,
            )
        )

        site_total_dues += b_dues
        site_total_paid += b_paid
        site_billed_apts += b_billed
        site_paid_apts += b_paid_apts
        site_partial_apts += b_partial_apts
        site_unpaid_apts += b_unpaid_apts
        site_overdue_apts += b_overdue_apts
        site_record_count += b_recs

    site_rem = site_total_dues - site_total_paid
    site_rate_pct, site_rate_disp = calculate_collection_rate(site_total_paid, site_total_dues)

    site_summary = SiteDuesAnalyticsSummary(
        total_dues_kurus=site_total_dues,
        collected_dues_kurus=site_total_paid,
        remaining_debt_kurus=site_rem,
        collection_rate_percent=site_rate_pct,
        collection_rate_display=site_rate_disp,
        total_blocks_count=len(blocks_out),
        billed_apartments_count=site_billed_apts,
        paid_apartments_count=site_paid_apts,
        partial_apartments_count=site_partial_apts,
        unpaid_apartments_count=site_unpaid_apts,
        overdue_apartments_count=site_overdue_apts,
        dues_record_count=site_record_count,
    )

    # 5. Ayrıntılı borç kayıtlarını filtrele (grafik bloklarını etkilemeden!)
    filtered: list[DueDetailAnalyticsItem] = []
    for rec in all_records:
        if block_id is not None and rec.block_id != block_id:
            continue

        if clean_tier is not None and rec.payment_tier != clean_tier:
            continue

        if overdue_only and not rec.is_overdue:
            continue

        if clean_status is not None:
            if clean_status == "PAID" and rec.payment_tier != "FULL":
                continue
            if clean_status == "PARTIAL" and rec.payment_tier != "PARTIAL":
                continue
            if clean_status == "UNPAID" and rec.payment_tier != "NONE":
                continue
            if clean_status == "OVERDUE" and not rec.is_overdue:
                continue

        if clean_search is not None:
            haystack = _tr_lower(
                f"{rec.resident_names} {rec.block_name} {rec.apartment_number} "
                f"d.{rec.apartment_number} daire {rec.apartment_number}"
            )
            if clean_search not in haystack:
                continue

        filtered.append(rec)

    records_total = len(filtered)
    paged = filtered[offset : offset + limit]

    return AdminDuesAnalyticsResponse(
        period=clean_period,
        selected_block_id=block_id,
        available_periods=available_periods,
        block_expense_supported=False,
        site_summary=site_summary,
        blocks=blocks_out,
        records_total=records_total,
        limit=limit,
        offset=offset,
        records=paged,
    )


# ---------------------------------------------------------------------------
# FastAPI Uç Noktası (Yalnızca ADMIN)
# ---------------------------------------------------------------------------

@router.get(
    "/admin/analytics/dues",
    response_model=AdminDuesAnalyticsResponse,
    summary="Yönetici blok bazlı aidat analizi ve ayrıntılı borç takibi",
)
def get_admin_dues_analytics_endpoint(
    period: str | None = Query(default=None, description="YYYY-MM dönemi (boşsa tüm dönemler)"),
    block_id: int | None = Query(default=None, gt=0, description="Ayrıntılı liste için blok filtresi"),
    payment_tier: str | None = Query(default=None, description="Ödeme seviyesi: FULL, PARTIAL, NONE"),
    overdue_only: bool = Query(default=False, description="Yalnızca vadesi geçmiş borçları getir"),
    status: str | None = Query(default=None, description="Durum filtresi: PAID, PARTIAL, UNPAID, OVERDUE"),
    search: str | None = Query(default=None, max_length=120, description="Sakin adı veya daire no araması"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _admin: CurrentUser = Depends(require_roles("ADMIN")),
) -> AdminDuesAnalyticsResponse:
    return get_admin_dues_analytics(
        period=period,
        block_id=block_id,
        payment_tier=payment_tier,
        overdue_only=overdue_only,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
