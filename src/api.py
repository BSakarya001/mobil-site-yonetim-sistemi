"""Mobil Site Yönetim Sistemi — Merkezi FastAPI Uygulaması.

Tüm mobil istemci (Flet) ve tarayıcı doğrulama istekleri bu merkezi HTTP API
üzerinden yürütülür. İstemciler doğrudan SQLite veritabanına bağlanmaz.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import Depends, FastAPI, File, Form, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from src import services
from src.db import init_db
from src.fatura import render_verification_html
from src.schemas import (
    ApartmentCreate,
    ApartmentResidentClose,
    ApartmentResidentCreate,
    ApartmentResidentResponse,
    ApartmentResponse,
    ApartmentStatusUpdate,
    ApprovePaymentResponse,
    BlockCreate,
    BlockResponse,
    DueBatchCreate,
    DueBatchResponse,
    DueResponse,
    FinanceSummaryResponse,
    HealthResponse,
    LoginRequest,
    ManualPaymentCreate,
    MeResponse,
    PaymentRejectRequest,
    PaymentRequestResponse,
    PaymentResponse,
    ReceiptResponse,
    ReceiptVerifyResponse,
    ResidentSummaryResponse,
    ResidentUserCreate,
    TokenResponse,
    TransactionCreate,
    TransactionResponse,
    UserResponse,
)
from src.security import (
    CurrentUser,
    get_client_ip,
    get_current_user,
    require_roles,
    verify_rate_limiter,
)
from src.utils import AppError, MAX_ATTACHMENT_BYTES, get_logger, load_settings

logger = get_logger(__name__)

API_PREFIX = "/api/v1"


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


def create_app() -> FastAPI:
    """FastAPI uygulamasını yapılandırır ve döndürür."""
    settings = load_settings()

    application = FastAPI(
        title="Mobil Site Yönetim Sistemi API",
        description=(
            "Python tabanlı Mobil Site Yönetim Sistemi merkezi backend API'si. "
            "Kimlik doğrulama için JSON girişi ve HTTP Bearer JWT kullanılır."
        ),
        version="1.0.0",
        lifespan=_lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # ------------------------------------------------------------------
    # Ortak Hata Yönetimi (iç hata / stack trace sızdırılmaz)
    # ------------------------------------------------------------------

    @application.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.to_detail()},
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        safe_errors = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": str(err.get("msg", "Geçersiz değer")),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "detail": {
                    "code": "VALIDATION_ERROR",
                    "message": "Gönderilen veriler doğrulama kurallarına uymuyor.",
                    "errors": safe_errors,
                }
            },
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        logger.exception("Beklenmeyen sunucu hatası oluştu.")
        return JSONResponse(
            status_code=500,
            content={
                "detail": {
                    "code": "INTERNAL_ERROR",
                    "message": "Beklenmeyen bir sunucu hatası oluştu.",
                }
            },
        )

    # ------------------------------------------------------------------
    # Sağlık Kontrolü
    # ------------------------------------------------------------------

    @application.get(
        f"{API_PREFIX}/health",
        response_model=HealthResponse,
        tags=["Sistem"],
        summary="Servis sağlık kontrolü",
    )
    def health_check() -> HealthResponse:
        return HealthResponse(status="ok")

    # ------------------------------------------------------------------
    # Kimlik Doğrulama
    # ------------------------------------------------------------------

    @application.post(
        f"{API_PREFIX}/auth/login",
        response_model=TokenResponse,
        tags=["Kimlik Doğrulama"],
        summary="Kullanıcı girişi (JWT üretimi)",
    )
    def login(payload: LoginRequest, request: Request) -> TokenResponse:
        client_ip = get_client_ip(request)
        return services.authenticate_user(payload.email, payload.password, client_ip)

    @application.get(
        f"{API_PREFIX}/auth/me",
        response_model=MeResponse,
        tags=["Kimlik Doğrulama"],
        summary="Giriş yapan kullanıcının profil ve daire bilgileri",
    )
    def auth_me(user: CurrentUser = Depends(get_current_user)) -> MeResponse:
        return services.get_me_info(user)

    # ------------------------------------------------------------------
    # Blok, Daire ve Sakin Yönetimi (Yalnız Yönetici)
    # ------------------------------------------------------------------

    @application.get(
        f"{API_PREFIX}/blocks",
        response_model=list[BlockResponse],
        tags=["Site Yönetimi"],
        summary="Blok listesi",
    )
    def get_blocks(_admin: CurrentUser = Depends(require_roles("ADMIN"))) -> list[BlockResponse]:
        return services.list_blocks()

    @application.post(
        f"{API_PREFIX}/blocks",
        response_model=BlockResponse,
        status_code=201,
        tags=["Site Yönetimi"],
        summary="Yeni blok oluştur",
    )
    def post_block(
        payload: BlockCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> BlockResponse:
        return services.create_block(admin, payload)

    @application.get(
        f"{API_PREFIX}/apartments",
        response_model=list[ApartmentResponse],
        tags=["Site Yönetimi"],
        summary="Daire listesi",
    )
    def get_apartments(
        block_id: int | None = Query(default=None, gt=0),
        active_only: bool = Query(default=False),
        _admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> list[ApartmentResponse]:
        return services.list_apartments(block_id=block_id, active_only=active_only)

    @application.post(
        f"{API_PREFIX}/apartments",
        response_model=ApartmentResponse,
        status_code=201,
        tags=["Site Yönetimi"],
        summary="Yeni daire oluştur",
    )
    def post_apartment(
        payload: ApartmentCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ApartmentResponse:
        return services.create_apartment(admin, payload)

    @application.patch(
        f"{API_PREFIX}/apartments/{{apartment_id}}",
        response_model=ApartmentResponse,
        tags=["Site Yönetimi"],
        summary="Daire aktif/pasif durumunu güncelle",
    )
    def patch_apartment_status(
        apartment_id: int,
        payload: ApartmentStatusUpdate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ApartmentResponse:
        return services.update_apartment_status(admin, apartment_id, payload.active)

    @application.get(
        f"{API_PREFIX}/users",
        response_model=list[UserResponse],
        tags=["Site Yönetimi"],
        summary="Kullanıcı listesi",
    )
    def get_users(_admin: CurrentUser = Depends(require_roles("ADMIN"))) -> list[UserResponse]:
        return services.list_users()

    @application.post(
        f"{API_PREFIX}/users",
        response_model=UserResponse,
        status_code=201,
        tags=["Site Yönetimi"],
        summary="Yeni site sakini hesabı oluştur",
    )
    def post_user(
        payload: ResidentUserCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> UserResponse:
        return services.create_resident_user(admin, payload)

    @application.get(
        f"{API_PREFIX}/apartments/{{apartment_id}}/residents",
        response_model=list[ApartmentResidentResponse],
        tags=["Site Yönetimi"],
        summary="Dairenin mevcut ve geçmiş sakin ilişkileri",
    )
    def get_apartment_residents(
        apartment_id: int,
        _admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> list[ApartmentResidentResponse]:
        return services.list_apartment_residents(apartment_id)

    @application.post(
        f"{API_PREFIX}/apartments/{{apartment_id}}/residents",
        response_model=ApartmentResidentResponse,
        status_code=201,
        tags=["Site Yönetimi"],
        summary="Site sakinini daireye bağla (Malik/Kiracı)",
    )
    def post_apartment_resident(
        apartment_id: int,
        payload: ApartmentResidentCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ApartmentResidentResponse:
        return services.assign_resident_to_apartment(admin, apartment_id, payload)

    @application.patch(
        f"{API_PREFIX}/apartments/{{apartment_id}}/residents/{{relation_id}}",
        response_model=ApartmentResidentResponse,
        tags=["Site Yönetimi"],
        summary="Aktif daire-sakin ilişkisini bitiş tarihi ile kapat",
    )
    def patch_apartment_resident(
        apartment_id: int,
        relation_id: int,
        payload: ApartmentResidentClose,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ApartmentResidentResponse:
        return services.close_apartment_resident(admin, apartment_id, relation_id, payload)

    # ------------------------------------------------------------------
    # Aidat ve Borç Yönetimi
    # ------------------------------------------------------------------

    @application.get(
        f"{API_PREFIX}/dues",
        response_model=list[DueResponse],
        tags=["Aidat ve Borçlar"],
        summary="Yetkili aidat borçlarını listele",
    )
    def get_dues(
        period: str | None = Query(default=None),
        apartment_id: int | None = Query(default=None, gt=0),
        user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT", "AUDITOR")),
    ) -> list[DueResponse]:
        return services.list_dues(user, period=period, apartment_id=apartment_id)

    @application.post(
        f"{API_PREFIX}/dues/batch",
        response_model=DueBatchResponse,
        status_code=201,
        tags=["Aidat ve Borçlar"],
        summary="Aktif dairelere toplu aidat tahakkuku oluştur",
    )
    def post_dues_batch(
        payload: DueBatchCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> DueBatchResponse:
        return services.create_batch_dues(admin, payload)

    # ------------------------------------------------------------------
    # Ödeme Bildirimleri ve Tahsilatlar
    # ------------------------------------------------------------------

    @application.get(
        f"{API_PREFIX}/payment-requests",
        response_model=list[PaymentRequestResponse],
        tags=["Ödemeler"],
        summary="Ödeme bildirimlerini listele",
    )
    def get_payment_requests(
        status: str | None = Query(default=None),
        user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT")),
    ) -> list[PaymentRequestResponse]:
        return services.list_payment_requests(user, status=status)

    @application.post(
        f"{API_PREFIX}/payment-requests",
        response_model=PaymentRequestResponse,
        status_code=201,
        tags=["Ödemeler"],
        summary="Site sakini ödeme bildirimi ve isteğe bağlı dekont yükleme",
    )
    async def post_payment_request(
        due_id: int = Form(..., gt=0),
        amount_kurus: int = Form(..., gt=0),
        reference: str = Form(..., min_length=2, max_length=120),
        attachment: UploadFile | None = File(default=None),
        resident: CurrentUser = Depends(require_roles("RESIDENT")),
    ) -> PaymentRequestResponse:
        attachment_bytes: bytes | None = None
        if attachment is not None:
            # Yükleme boyutunu akışta sınırlandır (5 MB üzerini bellek doldurmadan reddet)
            chunks: list[bytes] = []
            total_size = 0
            while True:
                chunk = await attachment.read(65536)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_ATTACHMENT_BYTES:
                    await attachment.close()
                    raise AppError(
                        413,
                        "FILE_TOO_LARGE",
                        "Dekont dosyası en fazla 5 MB olabilir.",
                    )
                chunks.append(chunk)
            await attachment.close()
            attachment_bytes = b"".join(chunks)

        return services.create_payment_request(
            user=resident,
            due_id=due_id,
            amount_kurus=amount_kurus,
            reference=reference,
            attachment_bytes=attachment_bytes,
        )

    @application.get(
        f"{API_PREFIX}/payment-requests/{{request_id}}/attachment",
        tags=["Ödemeler"],
        summary="Özel dekont dosyasını yetkili olarak indir",
    )
    def get_payment_request_attachment(
        request_id: int,
        user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT")),
    ) -> FileResponse:
        path, mime = services.get_payment_request_attachment_path(user, request_id)
        return FileResponse(
            path=str(path),
            media_type=mime,
            headers={"Cache-Control": "no-store"},
        )

    @application.post(
        f"{API_PREFIX}/payment-requests/{{request_id}}/approve",
        response_model=ApprovePaymentResponse,
        tags=["Ödemeler"],
        summary="Ödeme bildirimini atomik olarak onayla ve QR makbuz üret",
    )
    def post_approve_payment_request(
        request_id: int,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ApprovePaymentResponse:
        return services.approve_payment_request(admin, request_id)

    @application.post(
        f"{API_PREFIX}/payment-requests/{{request_id}}/reject",
        response_model=PaymentRequestResponse,
        tags=["Ödemeler"],
        summary="Ödeme bildirimini gerekçeli reddet",
    )
    def post_reject_payment_request(
        request_id: int,
        payload: PaymentRejectRequest,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> PaymentRequestResponse:
        return services.reject_payment_request(admin, request_id, payload.reason)

    @application.get(
        f"{API_PREFIX}/payments",
        response_model=list[PaymentResponse],
        tags=["Ödemeler"],
        summary="Onaylı tahsilat geçmişini listele",
    )
    def get_payments(
        due_id: int | None = Query(default=None, gt=0),
        user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT", "AUDITOR")),
    ) -> list[PaymentResponse]:
        return services.list_payments(user, due_id=due_id)

    @application.post(
        f"{API_PREFIX}/payments/manual",
        response_model=ApprovePaymentResponse,
        status_code=201,
        tags=["Ödemeler"],
        summary="Yönetici manuel tahsilat kaydı (idempotency korumalı)",
    )
    def post_manual_payment(
        payload: ManualPaymentCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ApprovePaymentResponse:
        return services.create_manual_payment(admin, payload)

    # ------------------------------------------------------------------
    # Makbuz ve Zorunlu QR Doğrulama (Sıra Önemli: /verify/{token} önce!)
    # ------------------------------------------------------------------

    @application.get(
        f"{API_PREFIX}/receipts/verify/{{token}}",
        response_model=ReceiptVerifyResponse,
        tags=["Makbuz ve QR Doğrulama"],
        summary="Açık QR makbuz doğrulama (JSON — kişisel veri içermez)",
    )
    def verify_receipt_json(
        token: str,
        request: Request,
        response: Response,
    ) -> ReceiptVerifyResponse:
        cfg = load_settings()
        verify_rate_limiter.check_and_record(
            get_client_ip(request),
            cfg.verify_rate_limit_max_requests,
            cfg.verify_rate_limit_window_seconds,
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"

        is_valid, receipt_no = services.verify_receipt_by_token(token)
        if not is_valid or not receipt_no:
            return JSONResponse(  # type: ignore[return-value]
                status_code=404,
                content={
                    "detail": {
                        "code": "RECEIPT_INVALID",
                        "message": "Geçerli bir makbuz bulunamadı veya belge iptal edilmiştir.",
                    }
                },
                headers={
                    "Cache-Control": "no-store",
                    "Referrer-Policy": "no-referrer",
                    "X-Content-Type-Options": "nosniff",
                },
            )
        return ReceiptVerifyResponse(status="VALID", receipt_no=receipt_no)

    @application.get(
        "/verify/receipts/{token}",
        response_class=HTMLResponse,
        tags=["Makbuz ve QR Doğrulama"],
        summary="Türkçe tarayıcı QR makbuz doğrulama sayfası",
    )
    def verify_receipt_page(token: str, request: Request) -> HTMLResponse:
        cfg = load_settings()
        verify_rate_limiter.check_and_record(
            get_client_ip(request),
            cfg.verify_rate_limit_max_requests,
            cfg.verify_rate_limit_window_seconds,
        )
        is_valid, receipt_no = services.verify_receipt_by_token(token)
        html_body = render_verification_html(is_valid=is_valid, receipt_no=receipt_no)
        return HTMLResponse(
            content=html_body,
            status_code=200 if is_valid else 404,
            headers={
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @application.get(
        f"{API_PREFIX}/receipts/{{receipt_id}}",
        response_model=ReceiptResponse,
        tags=["Makbuz ve QR Doğrulama"],
        summary="Yetkili makbuz üst verisi ve doğrulama bağlantısı",
    )
    def get_receipt(
        receipt_id: int,
        user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT", "AUDITOR")),
    ) -> ReceiptResponse:
        return services.get_receipt_metadata(user, receipt_id)

    @application.get(
        f"{API_PREFIX}/receipts/{{receipt_id}}/pdf",
        tags=["Makbuz ve QR Doğrulama"],
        summary="QR kodlu tahsilat makbuzu PDF dosyasını yetkili indir",
    )
    def get_receipt_pdf(
        receipt_id: int,
        user: CurrentUser = Depends(require_roles("ADMIN", "RESIDENT", "AUDITOR")),
    ) -> FileResponse:
        path, filename = services.get_receipt_pdf_path(user, receipt_id)
        return FileResponse(
            path=str(path),
            media_type="application/pdf",
            filename=filename,
            headers={"Cache-Control": "no-store"},
        )

    @application.post(
        f"{API_PREFIX}/receipts/{{receipt_id}}/regenerate",
        response_model=ReceiptResponse,
        tags=["Makbuz ve QR Doğrulama"],
        summary="Mevcut makbuz PDF'ini aynı seri no ve QR kodu ile yeniden üret",
    )
    def post_regenerate_receipt(
        receipt_id: int,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> ReceiptResponse:
        return services.regenerate_receipt_pdf(admin, receipt_id)

    # ------------------------------------------------------------------
    # Gelir-Gider ve Finansal Raporlama
    # ------------------------------------------------------------------

    @application.get(
        f"{API_PREFIX}/transactions",
        response_model=list[TransactionResponse],
        tags=["Finans ve Raporlar"],
        summary="Gelir-gider hareketlerini listele ve filtrele",
    )
    def get_transactions(
        direction: str | None = Query(default=None),
        category: str | None = Query(default=None),
        date_from: str | None = Query(default=None),
        date_to: str | None = Query(default=None),
        _user: CurrentUser = Depends(require_roles("ADMIN", "AUDITOR")),
    ) -> list[TransactionResponse]:
        return services.list_transactions(
            direction=direction,
            category=category,
            date_from=date_from,
            date_to=date_to,
        )

    @application.post(
        f"{API_PREFIX}/transactions",
        response_model=TransactionResponse,
        status_code=201,
        tags=["Finans ve Raporlar"],
        summary="Manuel gelir veya gider kaydı oluştur",
    )
    def post_transaction(
        payload: TransactionCreate,
        admin: CurrentUser = Depends(require_roles("ADMIN")),
    ) -> TransactionResponse:
        return services.create_transaction(admin, payload)

    @application.get(
        f"{API_PREFIX}/reports/summary",
        response_model=FinanceSummaryResponse,
        tags=["Finans ve Raporlar"],
        summary="Yönetici ve Denetçi finansal özet raporu",
    )
    def get_reports_summary(
        period: str | None = Query(default=None),
        _user: CurrentUser = Depends(require_roles("ADMIN", "AUDITOR")),
    ) -> FinanceSummaryResponse:
        return services.get_finance_summary(period=period)

    @application.get(
        f"{API_PREFIX}/reports/my-summary",
        response_model=ResidentSummaryResponse,
        tags=["Finans ve Raporlar"],
        summary="Site sakini kişisel finans özeti",
    )
    def get_my_summary(
        resident: CurrentUser = Depends(require_roles("RESIDENT")),
    ) -> ResidentSummaryResponse:
        return services.get_resident_summary(resident)

    # ------------------------------------------------------------------
    # Geliştirici B İletişim Modülü (arıza/talep ve duyuru router'ı)
    # ------------------------------------------------------------------
    from src import api_iletisim

    application.include_router(api_iletisim.router, prefix=API_PREFIX)

    # ------------------------------------------------------------------
    # Yöneticiye Özel Blok Aidat Analizi ve Borç Takibi Router'ı
    # ------------------------------------------------------------------
    from src import api_analiz

    application.include_router(api_analiz.router, prefix=API_PREFIX)

    return application


app = create_app()
