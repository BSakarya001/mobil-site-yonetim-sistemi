"""FastAPI istek ve yanıt Pydantic v2 şemaları.

Alan adları API sözleşmesine uygun olarak İngilizce snake_case biçimindedir.
Para tutarlarında StrictInt (kuruş) kullanılarak float kabulü engellenir.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt


class StrictInputModel(BaseModel):
    """İstemciden gelmemesi gereken (ör. role, user_id) fazla alanları reddeder."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------------------
# Sağlık ve Kimlik Doğrulama
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str = "ok"


class LoginRequest(StrictInputModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class AccessibleApartment(BaseModel):
    id: int
    block_id: int
    block_name: str
    number: str
    floor: int
    relation_type: str


class MeResponse(BaseModel):
    id: int
    ad_soyad: str
    email: str
    role: str
    apartments: list[AccessibleApartment]


# ---------------------------------------------------------------------------
# Blok, Daire ve Sakin Yönetimi
# ---------------------------------------------------------------------------

class BlockCreate(StrictInputModel):
    name: str = Field(min_length=1, max_length=60)


class BlockResponse(BaseModel):
    id: int
    name: str
    active: bool


class ApartmentCreate(StrictInputModel):
    block_id: StrictInt = Field(gt=0)
    number: str = Field(min_length=1, max_length=20)
    floor: StrictInt = Field(ge=-5, le=200)


class ApartmentStatusUpdate(StrictInputModel):
    active: bool


class ApartmentResponse(BaseModel):
    id: int
    block_id: int
    block_name: str
    number: str
    floor: int
    active: bool


class ResidentUserCreate(StrictInputModel):
    """Yönetici tarafından yeni site sakini oluşturma isteği.

    Rol sunucu tarafında her zaman RESIDENT olarak atanır; istemciden alınmaz.
    """

    ad_soyad: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: int
    ad_soyad: str
    email: str
    role: str
    active: bool
    created_at: str


class ApartmentResidentCreate(StrictInputModel):
    user_id: StrictInt = Field(gt=0)
    relation_type: Literal["OWNER", "TENANT"]
    start_date: str = Field(min_length=10, max_length=10)


class ApartmentResidentClose(StrictInputModel):
    end_date: str = Field(min_length=10, max_length=10)


class ApartmentResidentResponse(BaseModel):
    id: int
    apartment_id: int
    user_id: int
    user_ad_soyad: str
    user_email: str
    relation_type: str
    start_date: str
    end_date: str | None


# ---------------------------------------------------------------------------
# Aidat ve Borç Yönetimi
# ---------------------------------------------------------------------------

class DueBatchCreate(StrictInputModel):
    period: str = Field(min_length=7, max_length=7)
    due_date: str = Field(min_length=10, max_length=10)
    amount_kurus: StrictInt = Field(gt=0)


class DueBatchResponse(BaseModel):
    period: str
    due_date: str
    amount_kurus: int
    created_count: int
    skipped_count: int


class DueResponse(BaseModel):
    id: int
    apartment_id: int
    block_name: str
    apartment_number: str
    period: str
    due_date: str
    amount_kurus: int
    paid_kurus: int
    remaining_kurus: int
    status: Literal["PAID", "OVERDUE", "PARTIAL", "UNPAID"]


# ---------------------------------------------------------------------------
# Ödeme Bildirimleri ve Tahsilatlar
# ---------------------------------------------------------------------------

class PaymentRequestResponse(BaseModel):
    id: int
    due_id: int
    apartment_id: int
    block_name: str
    apartment_number: str
    period: str
    resident_id: int
    resident_name: str
    amount_kurus: int
    reference: str
    has_attachment: bool
    status: str
    reviewed_by: int | None
    reviewed_at: str | None
    rejection_reason: str | None
    created_at: str


class PaymentRejectRequest(StrictInputModel):
    reason: str = Field(min_length=3, max_length=500)


class ManualPaymentCreate(StrictInputModel):
    due_id: StrictInt = Field(gt=0)
    amount_kurus: StrictInt = Field(gt=0)
    paid_at: str = Field(min_length=10, max_length=32)
    idempotency_key: str = Field(min_length=4, max_length=128)
    note: str | None = Field(default=None, max_length=300)


class PaymentResponse(BaseModel):
    id: int
    due_id: int
    apartment_id: int
    block_name: str
    apartment_number: str
    period: str
    request_id: int | None
    amount_kurus: int
    paid_at: str
    recorded_by: int
    receipt_id: int | None
    receipt_no: str | None
    created_at: str


class ApprovePaymentResponse(BaseModel):
    payment: PaymentResponse
    remaining_kurus: int
    due_status: Literal["PAID", "OVERDUE", "PARTIAL", "UNPAID"]
    receipt_id: int
    receipt_no: str
    pdf_status: str
    verification_url: str
    verification_token: str


# ---------------------------------------------------------------------------
# Makbuz ve QR Doğrulama
# ---------------------------------------------------------------------------

class ReceiptResponse(BaseModel):
    id: int
    payment_id: int
    receipt_no: str
    verification_token: str
    verification_url: str
    verification_status: str
    pdf_status: str
    amount_kurus: int
    period: str
    block_name: str
    apartment_number: str
    paid_at: str
    created_at: str


class ReceiptVerifyResponse(BaseModel):
    """Açık QR doğrulama JSON yanıtı — kişisel veya finansal veri içermez."""

    status: Literal["VALID"]
    receipt_no: str


# ---------------------------------------------------------------------------
# Gelir-Gider ve Finansal Raporlama
# ---------------------------------------------------------------------------

class TransactionCreate(StrictInputModel):
    direction: Literal["INCOME", "EXPENSE"]
    category: str = Field(min_length=2, max_length=80)
    amount_kurus: StrictInt = Field(gt=0)
    transaction_date: str = Field(min_length=10, max_length=10)
    description: str = Field(min_length=2, max_length=300)


class TransactionResponse(BaseModel):
    id: int
    direction: str
    category: str
    amount_kurus: int
    transaction_date: str
    description: str
    payment_id: int | None
    created_by: int
    created_at: str


class MonthlyFinanceItem(BaseModel):
    month: str
    income_kurus: int
    expense_kurus: int
    net_kurus: int


class FinanceSummaryResponse(BaseModel):
    total_income_kurus: int
    total_expense_kurus: int
    net_cash_kurus: int
    period: str | None
    total_dues_kurus: int
    collected_dues_kurus: int
    remaining_debt_kurus: int
    collection_rate_percent: str | None
    collection_rate_display: str
    pending_payment_requests_count: int
    monthly_comparison: list[MonthlyFinanceItem]


class ResidentSummaryResponse(BaseModel):
    total_dues_kurus: int
    total_paid_kurus: int
    total_remaining_kurus: int
    overdue_count: int
    pending_requests_count: int
    apartments: list[AccessibleApartment]
