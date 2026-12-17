"""Merkezi FastAPI backend için HTTPX istemcisi ve geliştirme DEMO/Mock katmanı.

- Tüm canlı veri işlemleri HTTP API (JSON / multipart) üzerinden yürütülür.
- İstemci doğrudan SQLite çalıştırmaz.
- Erişim belirteci (JWT) yalnızca uygulama belleğinde tutulur; uygulama kapanınca temizlenir.
- Varsayılan mod gerçek API'dir (`demo_mode=False`). DEMO modu yalnızca geliştirme
  sırasında çevrimdışı arayüz testi için kullanıcı tarafından açıkça seçilebilir.
"""

from __future__ import annotations

import mimetypes
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import httpx


DEFAULT_API_BASE_URL = "http://127.0.0.1:8000/api/v1"


@dataclass
class ApiError(Exception):
    """API ve ağ hatalarını mobil ekranlarda tutarlı Türkçe mesajlarla sunar."""

    status_code: int
    code: str
    message: str
    is_network_error: bool = False
    is_unauthorized: bool = False

    def __str__(self) -> str:
        return self.message


class _DemoBackendStore:
    """Yalnızca açıkça seçilen DEMO (çevrimdışı geliştirme) modu için yapay bellek içi veri."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.current_role = "ADMIN"
        self.blocks = [
            {"id": 1, "name": "A Blok", "active": True},
            {"id": 2, "name": "B Blok", "active": True},
        ]
        self.apartments = [
            {"id": 1, "block_id": 1, "block_name": "A Blok", "number": "1", "floor": 1, "active": True},
            {"id": 2, "block_id": 1, "block_name": "A Blok", "number": "2", "floor": 1, "active": True},
            {"id": 3, "block_id": 2, "block_name": "B Blok", "number": "1", "floor": 1, "active": True},
        ]
        self.users = [
            {"id": 1, "ad_soyad": "Yönetici Demo", "email": "admin@ornek.site", "role": "ADMIN", "active": True, "created_at": "2026-12-01T09:00:00Z"},
            {"id": 2, "ad_soyad": "Ayşe Demo", "email": "sakin1@ornek.site", "role": "RESIDENT", "active": True, "created_at": "2026-12-01T09:00:00Z"},
            {"id": 3, "ad_soyad": "Mehmet Demo", "email": "sakin2@ornek.site", "role": "RESIDENT", "active": True, "created_at": "2026-12-01T09:00:00Z"},
            {"id": 4, "ad_soyad": "Denetçi Demo", "email": "denetci@ornek.site", "role": "AUDITOR", "active": True, "created_at": "2026-12-01T09:00:00Z"},
        ]
        self.relations: dict[int, list[dict[str, Any]]] = {
            1: [{"id": 1, "apartment_id": 1, "user_id": 2, "user_ad_soyad": "Ayşe Demo", "user_email": "sakin1@ornek.site", "relation_type": "OWNER", "start_date": "2026-01-01", "end_date": None}],
            2: [{"id": 2, "apartment_id": 2, "user_id": 3, "user_ad_soyad": "Mehmet Demo", "user_email": "sakin2@ornek.site", "relation_type": "TENANT", "start_date": "2026-06-01", "end_date": None}],
        }
        self.dues = [
            {"id": 1, "apartment_id": 1, "block_name": "A Blok", "apartment_number": "1", "period": "2026-11", "due_date": "2026-11-10", "amount_kurus": 150000, "paid_kurus": 50000, "remaining_kurus": 100000, "status": "OVERDUE"},
            {"id": 2, "apartment_id": 1, "block_name": "A Blok", "apartment_number": "1", "period": "2026-12", "due_date": "2026-12-25", "amount_kurus": 150000, "paid_kurus": 0, "remaining_kurus": 150000, "status": "UNPAID"},
            {"id": 3, "apartment_id": 2, "block_name": "A Blok", "apartment_number": "2", "period": "2026-12", "due_date": "2026-12-25", "amount_kurus": 150000, "paid_kurus": 150000, "remaining_kurus": 0, "status": "PAID"},
        ]
        self.payment_requests = [
            {"id": 1, "due_id": 2, "apartment_id": 1, "block_name": "A Blok", "apartment_number": "1", "period": "2026-12", "resident_id": 2, "resident_name": "Ayşe Demo", "amount_kurus": 50000, "reference": "EFT-DEMO-202612", "has_attachment": False, "status": "PENDING", "reviewed_by": None, "reviewed_at": None, "rejection_reason": None, "created_at": "2026-12-12T10:30:00Z"},
        ]
        self.payments = [
            {"id": 1, "due_id": 1, "apartment_id": 1, "block_name": "A Blok", "apartment_number": "1", "period": "2026-11", "request_id": None, "amount_kurus": 50000, "paid_at": "2026-11-15T14:00:00Z", "recorded_by": 1, "receipt_id": 1, "receipt_no": "MKB-2026-000001", "created_at": "2026-11-15T14:00:00Z"},
        ]
        self.receipts = {
            1: {
                "id": 1,
                "payment_id": 1,
                "receipt_no": "MKB-2026-000001",
                "verification_token": "DEMO-VALID-TOKEN-2026",
                "verification_url": "http://127.0.0.1:8000/verify/receipts/DEMO-VALID-TOKEN-2026",
                "verification_status": "ACTIVE",
                "pdf_status": "READY",
                "amount_kurus": 50000,
                "period": "2026-11",
                "block_name": "A Blok",
                "apartment_number": "1",
                "paid_at": "2026-11-15T14:00:00Z",
                "created_at": "2026-11-15T14:00:00Z",
            }
        }
        self.transactions = [
            {"id": 1, "direction": "INCOME", "category": "Aidat Tahsilatı", "amount_kurus": 200000, "transaction_date": "2026-11-15", "description": "Demo aidat tahsilatı", "payment_id": 1, "created_by": 1, "created_at": "2026-11-15T14:00:00Z"},
            {"id": 2, "direction": "EXPENSE", "category": "Enerji", "amount_kurus": 65000, "transaction_date": "2026-12-05", "description": "Ortak alan elektrik faturası (Demo)", "payment_id": None, "created_by": 1, "created_at": "2026-12-05T11:00:00Z"},
        ]
        self.tickets = [
            {"id": 1, "apartment_id": 1, "block_name": "A Blok", "apartment_number": "1", "user_id": 2, "resident_name": "Ayşe Demo", "category": "Asansör", "title": "Asansör aydınlatması titriyor", "description": "A Blok asansör tavan lambası zaman zaman sönüyor.", "status": "IN_PROGRESS", "admin_note": "Bakım firmasına bilgi verildi.", "created_at": "2026-12-10T09:15:00Z", "updated_at": "2026-12-11T13:00:00Z"},
        ]
        self.announcements = [
            {"id": 1, "title": "Hoş Geldiniz — DEMO Modu", "content": "Şu an çevrimdışı DEMO verileri görüntülenmektedir. Gerçek sunucu için giriş ekranından API adresini bağlayın.", "created_by": 1, "created_by_name": "Yönetici Demo", "created_at": "2026-12-12T08:00:00Z"},
        ]


class SiteApiClient:
    """Merkezi FastAPI backend ile iletişim kuran HTTPX istemcisi."""

    def __init__(
        self,
        base_url: str = DEFAULT_API_BASE_URL,
        *,
        demo_mode: bool = False,
        timeout_seconds: float = 15.0,
        on_unauthorized: Callable[[], None] | None = None,
    ) -> None:
        self._base_url = self._normalize_base_url(base_url)
        self.demo_mode = demo_mode
        self._timeout = httpx.Timeout(timeout_seconds, connect=5.0)
        self._token: str | None = None
        self._current_user: dict[str, Any] | None = None
        self._on_unauthorized = on_unauthorized
        self._demo = _DemoBackendStore()

    @staticmethod
    def _normalize_base_url(url: str) -> str:
        cleaned = (url or DEFAULT_API_BASE_URL).strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            cleaned = f"http://{cleaned}"
        if not cleaned.endswith("/api/v1"):
            cleaned = f"{cleaned}/api/v1"
        return cleaned

    @property
    def base_url(self) -> str:
        return self._base_url

    def set_base_url(self, url: str) -> None:
        self._base_url = self._normalize_base_url(url)

    @property
    def is_authenticated(self) -> bool:
        return bool(self._token)

    @property
    def current_user(self) -> dict[str, Any] | None:
        return self._current_user

    def logout(self) -> None:
        """Oturum belirtecini ve kullanıcı bilgisini yalnızca bellekten temizler."""
        self._token = None
        self._current_user = None

    def _auth_headers(self, required: bool = True) -> dict[str, str]:
        if not self._token:
            if required:
                raise ApiError(
                    401,
                    "AUTH_REQUIRED",
                    "Oturumunuz sona erdi. Lütfen yeniden giriş yapın.",
                    is_unauthorized=True,
                )
            return {}
        return {"Authorization": f"Bearer {self._token}"}

    def _parse_error_response(self, response: httpx.Response) -> ApiError:
        status = response.status_code
        code = f"HTTP_{status}"
        message = f"İstek başarısız oldu (HTTP {status})."
        try:
            data = response.json()
            detail = data.get("detail")
            if isinstance(detail, dict):
                code = str(detail.get("code") or code)
                message = str(detail.get("message") or message)
                if detail.get("errors"):
                    first_err = detail["errors"][0]
                    if isinstance(first_err, dict) and first_err.get("message"):
                        field = first_err.get("field", "")
                        message = f"{message} ({field}: {first_err['message']})"
            elif isinstance(detail, str):
                message = detail
            elif isinstance(detail, list) and detail:
                first = detail[0]
                if isinstance(first, dict):
                    message = str(first.get("msg") or message)
        except Exception:
            if status == 401:
                message = "Oturum geçersiz veya süresi dolmuş."
            elif status == 403:
                message = "Bu işlem için yetkiniz bulunmamaktadır."
            elif status == 404:
                message = "İstenen kayıt bulunamadı."
            elif status == 413:
                message = "Yüklenen dosya boyutu en fazla 5 MB olabilir."
            elif status == 415:
                message = "Yalnızca JPEG veya PNG görsel dosyaları yüklenebilir."

        is_unauth = status == 401
        if is_unauth and self._token is not None:
            self.logout()
            if self._on_unauthorized:
                self._on_unauthorized()
        return ApiError(status, code, message, is_unauthorized=is_unauth)

    def _request(
        self,
        method: str,
        path: str,
        *,
        auth: bool = True,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        expect_bytes: bool = False,
    ) -> Any:
        url = f"{self._base_url}{path}"
        headers = self._auth_headers(required=auth)
        clean_params = (
            {k: v for k, v in params.items() if v is not None and v != ""}
            if params
            else None
        )
        try:
            with httpx.Client(timeout=self._timeout) as client:
                response = client.request(
                    method,
                    url,
                    headers=headers,
                    params=clean_params,
                    json=json_body,
                    data=data,
                    files=files,
                )
        except (httpx.ConnectError, httpx.TimeoutException, httpx.RequestError) as exc:
            raise ApiError(
                0,
                "NETWORK_ERROR",
                "Sunucuya bağlanılamadı. Ağ bağlantınızı ve API adresini kontrol edip tekrar deneyin.",
                is_network_error=True,
            ) from exc

        if response.status_code >= 400:
            raise self._parse_error_response(response)

        if expect_bytes:
            disposition = response.headers.get("content-disposition", "")
            filename = "dosya.pdf"
            if "filename=" in disposition:
                filename = disposition.split("filename=")[-1].strip().strip('"')
            return response.content, filename

        if not response.content:
            return None
        return response.json()

    # ------------------------------------------------------------------
    # Sistem ve Kimlik Doğrulama
    # ------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        if self.demo_mode:
            return {"status": "ok", "mode": "DEMO"}
        return self._request("GET", "/health", auth=False)

    def login(self, email: str, password: str) -> dict[str, Any]:
        if self.demo_mode:
            email_l = email.strip().lower()
            role = "ADMIN"
            if "sakin" in email_l:
                role = "RESIDENT"
            elif "denet" in email_l:
                role = "AUDITOR"
            self._demo.current_role = role
            self._token = f"demo-token-{role.lower()}"
            self._current_user = self.get_me()
            return {"access_token": self._token, "token_type": "bearer", "expires_in": 3600}

        tok = self._request(
            "POST",
            "/auth/login",
            auth=False,
            json_body={"email": email.strip(), "password": password},
        )
        self._token = str(tok["access_token"])
        self._current_user = self.get_me()
        return tok

    def get_me(self) -> dict[str, Any]:
        if self.demo_mode:
            role = self._demo.current_role
            if role == "RESIDENT":
                return {
                    "id": 2,
                    "ad_soyad": "Ayşe Demo",
                    "email": "sakin1@ornek.site",
                    "role": "RESIDENT",
                    "apartments": [
                        {"id": 1, "block_id": 1, "block_name": "A Blok", "number": "1", "floor": 1, "relation_type": "OWNER"}
                    ],
                }
            if role == "AUDITOR":
                return {
                    "id": 4,
                    "ad_soyad": "Denetçi Demo",
                    "email": "denetci@ornek.site",
                    "role": "AUDITOR",
                    "apartments": [],
                }
            return {
                "id": 1,
                "ad_soyad": "Yönetici Demo",
                "email": "admin@ornek.site",
                "role": "ADMIN",
                "apartments": [],
            }

        me = self._request("GET", "/auth/me")
        self._current_user = me
        return me

    # ------------------------------------------------------------------
    # Blok, Daire ve Sakin Yönetimi
    # ------------------------------------------------------------------

    def list_blocks(self) -> list[dict[str, Any]]:
        if self.demo_mode:
            return list(self._demo.blocks)
        return self._request("GET", "/blocks")

    def create_block(self, name: str) -> dict[str, Any]:
        if self.demo_mode:
            item = {"id": len(self._demo.blocks) + 1, "name": name.strip(), "active": True}
            self._demo.blocks.append(item)
            return item
        return self._request("POST", "/blocks", json_body={"name": name.strip()})

    def list_apartments(
        self, block_id: int | None = None, active_only: bool = False
    ) -> list[dict[str, Any]]:
        if self.demo_mode:
            items = list(self._demo.apartments)
            if block_id is not None:
                items = [a for a in items if a["block_id"] == block_id]
            if active_only:
                items = [a for a in items if a["active"]]
            return items
        return self._request(
            "GET",
            "/apartments",
            params={"block_id": block_id, "active_only": active_only},
        )

    def create_apartment(self, block_id: int, number: str, floor: int) -> dict[str, Any]:
        if self.demo_mode:
            bname = next((b["name"] for b in self._demo.blocks if b["id"] == block_id), "Blok")
            item = {
                "id": len(self._demo.apartments) + 1,
                "block_id": int(block_id),
                "block_name": bname,
                "number": number.strip(),
                "floor": int(floor),
                "active": True,
            }
            self._demo.apartments.append(item)
            return item
        return self._request(
            "POST",
            "/apartments",
            json_body={"block_id": int(block_id), "number": number.strip(), "floor": int(floor)},
        )

    def update_apartment_status(self, apartment_id: int, active: bool) -> dict[str, Any]:
        if self.demo_mode:
            for a in self._demo.apartments:
                if a["id"] == apartment_id:
                    a["active"] = bool(active)
                    return a
            raise ApiError(404, "RESOURCE_NOT_FOUND", "Daire bulunamadı.")
        return self._request(
            "PATCH",
            f"/apartments/{apartment_id}",
            json_body={"active": bool(active)},
        )

    def list_users(self) -> list[dict[str, Any]]:
        if self.demo_mode:
            return list(self._demo.users)
        return self._request("GET", "/users")

    def create_resident_user(self, ad_soyad: str, email: str, password: str) -> dict[str, Any]:
        if self.demo_mode:
            item = {
                "id": len(self._demo.users) + 1,
                "ad_soyad": ad_soyad.strip(),
                "email": email.strip(),
                "role": "RESIDENT",
                "active": True,
                "created_at": "2026-12-13T12:00:00Z",
            }
            self._demo.users.append(item)
            return item
        return self._request(
            "POST",
            "/users",
            json_body={
                "ad_soyad": ad_soyad.strip(),
                "email": email.strip(),
                "password": password,
            },
        )

    def list_apartment_residents(self, apartment_id: int) -> list[dict[str, Any]]:
        if self.demo_mode:
            return list(self._demo.relations.get(apartment_id, []))
        return self._request("GET", f"/apartments/{apartment_id}/residents")

    def assign_resident(
        self, apartment_id: int, user_id: int, relation_type: str, start_date: str
    ) -> dict[str, Any]:
        if self.demo_mode:
            usr = next((u for u in self._demo.users if u["id"] == user_id), None)
            item = {
                "id": sum(len(v) for v in self._demo.relations.values()) + 1,
                "apartment_id": int(apartment_id),
                "user_id": int(user_id),
                "user_ad_soyad": usr["ad_soyad"] if usr else "Sakin",
                "user_email": usr["email"] if usr else "sakin@ornek.site",
                "relation_type": relation_type,
                "start_date": start_date,
                "end_date": None,
            }
            self._demo.relations.setdefault(int(apartment_id), []).append(item)
            return item
        return self._request(
            "POST",
            f"/apartments/{apartment_id}/residents",
            json_body={
                "user_id": int(user_id),
                "relation_type": relation_type,
                "start_date": start_date,
            },
        )

    def close_resident_relation(
        self, apartment_id: int, relation_id: int, end_date: str
    ) -> dict[str, Any]:
        if self.demo_mode:
            for r in self._demo.relations.get(apartment_id, []):
                if r["id"] == relation_id:
                    r["end_date"] = end_date
                    return r
            raise ApiError(404, "RESOURCE_NOT_FOUND", "İlişki kaydı bulunamadı.")
        return self._request(
            "PATCH",
            f"/apartments/{apartment_id}/residents/{relation_id}",
            json_body={"end_date": end_date},
        )

    # ------------------------------------------------------------------
    # Aidat ve Borçlar
    # ------------------------------------------------------------------

    def list_dues(
        self, period: str | None = None, apartment_id: int | None = None
    ) -> list[dict[str, Any]]:
        if self.demo_mode:
            items = list(self._demo.dues)
            if self._demo.current_role == "RESIDENT":
                items = [d for d in items if d["apartment_id"] == 1]
            if period:
                items = [d for d in items if d["period"] == period]
            if apartment_id is not None:
                items = [d for d in items if d["apartment_id"] == apartment_id]
            return items
        return self._request(
            "GET",
            "/dues",
            params={"period": period, "apartment_id": apartment_id},
        )

    def create_dues_batch(
        self, period: str, due_date: str, amount_kurus: int
    ) -> dict[str, Any]:
        if self.demo_mode:
            created = 0
            skipped = 0
            for apt in self._demo.apartments:
                if not apt["active"]:
                    continue
                exists = any(
                    d["apartment_id"] == apt["id"] and d["period"] == period
                    for d in self._demo.dues
                )
                if exists:
                    skipped += 1
                    continue
                self._demo.dues.append(
                    {
                        "id": len(self._demo.dues) + 1,
                        "apartment_id": apt["id"],
                        "block_name": apt["block_name"],
                        "apartment_number": apt["number"],
                        "period": period,
                        "due_date": due_date,
                        "amount_kurus": int(amount_kurus),
                        "paid_kurus": 0,
                        "remaining_kurus": int(amount_kurus),
                        "status": "UNPAID",
                    }
                )
                created += 1
            return {
                "period": period,
                "due_date": due_date,
                "amount_kurus": int(amount_kurus),
                "created_count": created,
                "skipped_count": skipped,
            }

        return self._request(
            "POST",
            "/dues/batch",
            json_body={
                "period": period.strip(),
                "due_date": due_date.strip(),
                "amount_kurus": int(amount_kurus),
            },
        )

    # ------------------------------------------------------------------
    # Ödeme Bildirimleri ve Tahsilatlar
    # ------------------------------------------------------------------

    def list_payment_requests(self, status: str | None = None) -> list[dict[str, Any]]:
        if self.demo_mode:
            items = list(self._demo.payment_requests)
            if status:
                items = [r for r in items if r["status"] == status]
            return items
        return self._request("GET", "/payment-requests", params={"status": status})

    def create_payment_request(
        self,
        due_id: int,
        amount_kurus: int,
        reference: str,
        attachment_path: str | Path | None = None,
    ) -> dict[str, Any]:
        if self.demo_mode:
            due = next((d for d in self._demo.dues if d["id"] == due_id), None)
            if not due:
                raise ApiError(404, "DUE_NOT_FOUND", "Borç kaydı bulunamadı.")
            if amount_kurus > due["remaining_kurus"]:
                raise ApiError(400, "AMOUNT_EXCEEDS_REMAINING", "Ödeme tutarı kalan borcu aşamaz.")
            item = {
                "id": len(self._demo.payment_requests) + 1,
                "due_id": int(due_id),
                "apartment_id": due["apartment_id"],
                "block_name": due["block_name"],
                "apartment_number": due["apartment_number"],
                "period": due["period"],
                "resident_id": 2,
                "resident_name": "Ayşe Demo",
                "amount_kurus": int(amount_kurus),
                "reference": reference.strip(),
                "has_attachment": bool(attachment_path),
                "status": "PENDING",
                "reviewed_by": None,
                "reviewed_at": None,
                "rejection_reason": None,
                "created_at": "2026-12-13T12:00:00Z",
            }
            self._demo.payment_requests.insert(0, item)
            return item

        form_data = {
            "due_id": str(int(due_id)),
            "amount_kurus": str(int(amount_kurus)),
            "reference": reference.strip(),
        }
        if attachment_path:
            fpath = Path(attachment_path)
            if not fpath.exists():
                raise ApiError(400, "FILE_MISSING", "Seçilen dekont dosyası bulunamadı.")
            if fpath.stat().st_size > 5 * 1024 * 1024:
                raise ApiError(413, "FILE_TOO_LARGE", "Dekont dosyası en fazla 5 MB olabilir.")
            mime, _ = mimetypes.guess_type(fpath.name)
            mime = mime or "application/octet-stream"
            with fpath.open("rb") as fh:
                return self._request(
                    "POST",
                    "/payment-requests",
                    data=form_data,
                    files={"attachment": (fpath.name, fh.read(), mime)},
                )
        return self._request("POST", "/payment-requests", data=form_data)

    def approve_payment_request(self, request_id: int) -> dict[str, Any]:
        if self.demo_mode:
            req = next((r for r in self._demo.payment_requests if r["id"] == request_id), None)
            if not req or req["status"] != "PENDING":
                raise ApiError(409, "PAYMENT_REQUEST_ALREADY_REVIEWED", "Bu bildirim zaten işleme alınmış.")
            req["status"] = "APPROVED"
            due = next(d for d in self._demo.dues if d["id"] == req["due_id"])
            due["paid_kurus"] += req["amount_kurus"]
            due["remaining_kurus"] = max(0, due["amount_kurus"] - due["paid_kurus"])
            due["status"] = "PAID" if due["remaining_kurus"] == 0 else "PARTIAL"
            pay_id = len(self._demo.payments) + 1
            rec_id = len(self._demo.receipts) + 1
            rec_no = f"MKB-2026-{rec_id:06d}"
            token = f"DEMO-TOKEN-{rec_id:04d}"
            pay = {
                "id": pay_id,
                "due_id": due["id"],
                "apartment_id": due["apartment_id"],
                "block_name": due["block_name"],
                "apartment_number": due["apartment_number"],
                "period": due["period"],
                "request_id": req["id"],
                "amount_kurus": req["amount_kurus"],
                "paid_at": "2026-12-13T12:00:00Z",
                "recorded_by": 1,
                "receipt_id": rec_id,
                "receipt_no": rec_no,
                "created_at": "2026-12-13T12:00:00Z",
            }
            self._demo.payments.insert(0, pay)
            self._demo.receipts[rec_id] = {
                "id": rec_id,
                "payment_id": pay_id,
                "receipt_no": rec_no,
                "verification_token": token,
                "verification_url": f"http://127.0.0.1:8000/verify/receipts/{token}",
                "verification_status": "ACTIVE",
                "pdf_status": "READY",
                "amount_kurus": req["amount_kurus"],
                "period": due["period"],
                "block_name": due["block_name"],
                "apartment_number": due["apartment_number"],
                "paid_at": "2026-12-13T12:00:00Z",
                "created_at": "2026-12-13T12:00:00Z",
            }
            return {
                "payment": pay,
                "remaining_kurus": due["remaining_kurus"],
                "due_status": due["status"],
                "receipt_id": rec_id,
                "receipt_no": rec_no,
                "pdf_status": "READY",
                "verification_url": f"http://127.0.0.1:8000/verify/receipts/{token}",
                "verification_token": token,
            }

        return self._request("POST", f"/payment-requests/{request_id}/approve")

    def reject_payment_request(self, request_id: int, reason: str) -> dict[str, Any]:
        if self.demo_mode:
            req = next((r for r in self._demo.payment_requests if r["id"] == request_id), None)
            if not req or req["status"] != "PENDING":
                raise ApiError(409, "PAYMENT_REQUEST_ALREADY_REVIEWED", "Bu bildirim zaten işleme alınmış.")
            req["status"] = "REJECTED"
            req["rejection_reason"] = reason.strip()
            return req
        return self._request(
            "POST",
            f"/payment-requests/{request_id}/reject",
            json_body={"reason": reason.strip()},
        )

    def download_attachment(self, request_id: int) -> tuple[bytes, str]:
        if self.demo_mode:
            raise ApiError(404, "ATTACHMENT_NOT_FOUND", "DEMO modunda dekont dosyası bulunmuyor.")
        return self._request("GET", f"/payment-requests/{request_id}/attachment", expect_bytes=True)

    def list_payments(self, due_id: int | None = None) -> list[dict[str, Any]]:
        if self.demo_mode:
            items = list(self._demo.payments)
            if due_id is not None:
                items = [p for p in items if p["due_id"] == due_id]
            return items
        return self._request("GET", "/payments", params={"due_id": due_id})

    def create_manual_payment(
        self,
        due_id: int,
        amount_kurus: int,
        paid_at: str,
        *,
        idempotency_key: str | None = None,
        note: str | None = None,
    ) -> dict[str, Any]:
        key = idempotency_key or f"manual-{uuid.uuid4().hex}"
        if self.demo_mode:
            due = next((d for d in self._demo.dues if d["id"] == due_id), None)
            if not due:
                raise ApiError(404, "DUE_NOT_FOUND", "Borç kaydı bulunamadı.")
            if amount_kurus > due["remaining_kurus"]:
                raise ApiError(400, "AMOUNT_EXCEEDS_REMAINING", "Tutar kalan borcu aşamaz.")
            due["paid_kurus"] += amount_kurus
            due["remaining_kurus"] = max(0, due["amount_kurus"] - due["paid_kurus"])
            due["status"] = "PAID" if due["remaining_kurus"] == 0 else "PARTIAL"
            pay_id = len(self._demo.payments) + 1
            rec_id = len(self._demo.receipts) + 1
            rec_no = f"MKB-2026-{rec_id:06d}"
            pay = {
                "id": pay_id,
                "due_id": due["id"],
                "apartment_id": due["apartment_id"],
                "block_name": due["block_name"],
                "apartment_number": due["apartment_number"],
                "period": due["period"],
                "request_id": None,
                "amount_kurus": int(amount_kurus),
                "paid_at": paid_at,
                "recorded_by": 1,
                "receipt_id": rec_id,
                "receipt_no": rec_no,
                "created_at": "2026-12-13T12:00:00Z",
            }
            self._demo.payments.insert(0, pay)
            return {
                "payment": pay,
                "remaining_kurus": due["remaining_kurus"],
                "due_status": due["status"],
                "receipt_id": rec_id,
                "receipt_no": rec_no,
                "pdf_status": "READY",
                "verification_url": f"http://127.0.0.1:8000/verify/receipts/DEMO-TOKEN-{rec_id:04d}",
                "verification_token": f"DEMO-TOKEN-{rec_id:04d}",
            }

        payload: dict[str, Any] = {
            "due_id": int(due_id),
            "amount_kurus": int(amount_kurus),
            "paid_at": paid_at.strip(),
            "idempotency_key": key,
        }
        if note and note.strip():
            payload["note"] = note.strip()
        return self._request("POST", "/payments/manual", json_body=payload)

    # ------------------------------------------------------------------
    # Makbuz ve Zorunlu QR Doğrulama
    # ------------------------------------------------------------------

    def get_receipt(self, receipt_id: int) -> dict[str, Any]:
        if self.demo_mode:
            rec = self._demo.receipts.get(receipt_id)
            if not rec:
                raise ApiError(404, "RECEIPT_NOT_FOUND", "Makbuz bulunamadı.")
            return rec
        return self._request("GET", f"/receipts/{receipt_id}")

    def download_receipt_pdf(self, receipt_id: int) -> tuple[bytes, str]:
        if self.demo_mode:
            raise ApiError(
                400,
                "DEMO_NO_PDF",
                "Gerçek QR kodlu PDF makbuz indirmek için canlı backend sunucusuna bağlanın.",
            )
        return self._request("GET", f"/receipts/{receipt_id}/pdf", expect_bytes=True)

    def regenerate_receipt(self, receipt_id: int) -> dict[str, Any]:
        if self.demo_mode:
            return self.get_receipt(receipt_id)
        return self._request("POST", f"/receipts/{receipt_id}/regenerate")

    def verify_receipt_token(self, token: str) -> dict[str, Any]:
        """Açık QR doğrulama uç noktası (`GET /api/v1/receipts/verify/{token}`).

        Kullanıcı tam doğrulama URL'si yapıştırırsa son yol parçasını otomatik ayıklar.
        - Geçerli (200): `{"state": "VALID", "receipt_no": "MKB-..."}`
        - Geçersiz / İptal (404): `{"state": "INVALID", "message": "..."}`
        - Ağ / Sunucu hatası: `{"state": "NETWORK_ERROR", "message": "Doğrulanamadı — tekrar deneyin"}`
        """
        raw = (token or "").strip()
        if "/verify/receipts/" in raw:
            raw = raw.split("/verify/receipts/")[-1].split("?")[0].strip("/")
        elif "/receipts/verify/" in raw:
            raw = raw.split("/receipts/verify/")[-1].split("?")[0].strip("/")

        if not raw:
            return {"state": "INVALID", "message": "Lütfen geçerli bir doğrulama kodu girin."}

        if self.demo_mode:
            for rec in self._demo.receipts.values():
                if rec["verification_token"] == raw and rec["verification_status"] == "ACTIVE":
                    return {"state": "VALID", "receipt_no": rec["receipt_no"]}
            return {
                "state": "INVALID",
                "message": "Belge doğrulanamadı. Kod geçersiz veya iptal edilmiş olabilir.",
            }

        try:
            data = self._request("GET", f"/receipts/verify/{raw}", auth=False)
            if isinstance(data, dict) and data.get("status") == "VALID" and data.get("receipt_no"):
                return {"state": "VALID", "receipt_no": str(data["receipt_no"])}
            return {
                "state": "INVALID",
                "message": "Belge geçerli değil.",
            }
        except ApiError as err:
            if err.is_network_error or err.status_code >= 500 or err.status_code == 429:
                msg = (
                    "Çok fazla doğrulama isteği gönderildi — lütfen biraz sonra tekrar deneyin."
                    if err.status_code == 429
                    else "Doğrulanamadı — tekrar deneyin."
                )
                return {"state": "NETWORK_ERROR", "message": msg}
            return {
                "state": "INVALID",
                "message": err.message or "Belge geçersiz veya geri çekilmiş.",
            }

    # ------------------------------------------------------------------
    # Gelir-Gider ve Finansal Raporlar
    # ------------------------------------------------------------------

    def list_transactions(
        self,
        *,
        direction: str | None = None,
        category: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[dict[str, Any]]:
        if self.demo_mode:
            items = list(self._demo.transactions)
            if direction:
                items = [t for t in items if t["direction"] == direction]
            if category:
                items = [t for t in items if category.lower() in t["category"].lower()]
            return items
        return self._request(
            "GET",
            "/transactions",
            params={
                "direction": direction,
                "category": category,
                "date_from": date_from,
                "date_to": date_to,
            },
        )

    def create_transaction(
        self,
        direction: str,
        category: str,
        amount_kurus: int,
        transaction_date: str,
        description: str,
    ) -> dict[str, Any]:
        if self.demo_mode:
            item = {
                "id": len(self._demo.transactions) + 1,
                "direction": direction,
                "category": category.strip(),
                "amount_kurus": int(amount_kurus),
                "transaction_date": transaction_date.strip(),
                "description": description.strip(),
                "payment_id": None,
                "created_by": 1,
                "created_at": "2026-12-13T12:00:00Z",
            }
            self._demo.transactions.insert(0, item)
            return item
        return self._request(
            "POST",
            "/transactions",
            json_body={
                "direction": direction,
                "category": category.strip(),
                "amount_kurus": int(amount_kurus),
                "transaction_date": transaction_date.strip(),
                "description": description.strip(),
            },
        )

    def get_finance_summary(self, period: str | None = None) -> dict[str, Any]:
        if self.demo_mode:
            inc = sum(t["amount_kurus"] for t in self._demo.transactions if t["direction"] == "INCOME")
            exp = sum(t["amount_kurus"] for t in self._demo.transactions if t["direction"] == "EXPENSE")
            tot_dues = sum(d["amount_kurus"] for d in self._demo.dues)
            col_dues = sum(d["paid_kurus"] for d in self._demo.dues)
            rem = sum(d["remaining_kurus"] for d in self._demo.dues)
            rate = f"{(col_dues / tot_dues * 100):.1f}" if tot_dues else None
            pending = sum(1 for r in self._demo.payment_requests if r["status"] == "PENDING")
            return {
                "total_income_kurus": inc,
                "total_expense_kurus": exp,
                "net_cash_kurus": inc - exp,
                "period": period,
                "total_dues_kurus": tot_dues,
                "collected_dues_kurus": col_dues,
                "remaining_debt_kurus": rem,
                "collection_rate_percent": rate,
                "collection_rate_display": f"%{rate}" if rate else "N/A",
                "pending_payment_requests_count": pending,
                "monthly_comparison": [
                    {"month": "2026-11", "income_kurus": 200000, "expense_kurus": 0, "net_kurus": 200000},
                    {"month": "2026-12", "income_kurus": 0, "expense_kurus": 65000, "net_kurus": -65000},
                ],
            }
        return self._request("GET", "/reports/summary", params={"period": period})

    def get_my_summary(self) -> dict[str, Any]:
        if self.demo_mode:
            my_dues = [d for d in self._demo.dues if d["apartment_id"] == 1]
            return {
                "total_dues_kurus": sum(d["amount_kurus"] for d in my_dues),
                "total_paid_kurus": sum(d["paid_kurus"] for d in my_dues),
                "total_remaining_kurus": sum(d["remaining_kurus"] for d in my_dues),
                "overdue_count": sum(1 for d in my_dues if d["status"] == "OVERDUE"),
                "pending_requests_count": sum(
                    1 for r in self._demo.payment_requests if r["status"] == "PENDING"
                ),
                "apartments": [
                    {"id": 1, "block_id": 1, "block_name": "A Blok", "number": "1", "floor": 1, "relation_type": "OWNER"}
                ],
            }
        return self._request("GET", "/reports/my-summary")

    def get_admin_dues_analytics(
        self,
        *,
        period: str | None = None,
        block_id: int | None = None,
        payment_tier: str | None = None,
        overdue_only: bool = False,
        status: str | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Yöneticiye özel blok bazlı aidat analizi ve ayrıntılı borç takibi verisini getirir.

        Canlı modda (`demo_mode=False`) bağlantı veya sunucu hatası oluşursa kesinlikle
        otomatik olarak sahte DEMO verisine düşmez; `ApiError` fırlatır.
        """
        if self.demo_mode:
            if self._demo.current_role != "ADMIN":
                raise ApiError(403, "FORBIDDEN", "Bu işlem için yönetici yetkisi gereklidir.")

            available_periods = sorted({str(d["period"]) for d in self._demo.dues}, reverse=True)
            in_scope = [
                d for d in self._demo.dues if (not period or str(d["period"]) == period)
            ]
            apt_by_id = {int(a["id"]): a for a in self._demo.apartments}

            def _demo_residents(apt_id: int) -> list[str]:
                rels = self._demo.relations.get(apt_id, [])
                names: list[str] = []
                for r in rels:
                    if r.get("end_date") is None:
                        nm = str(r.get("user_ad_soyad", "")).strip()
                        if nm and nm not in names:
                            names.append(nm)
                return names

            all_recs: list[dict[str, Any]] = []
            for d in in_scope:
                apt = apt_by_id.get(int(d["apartment_id"]), {})
                b_id = int(apt.get("block_id", 1))
                amt = int(d["amount_kurus"])
                paid = int(d["paid_kurus"])
                rem = amt - paid
                tier = "FULL" if rem <= 0 else ("PARTIAL" if paid > 0 else "NONE")
                is_ov = str(d.get("status", "")).upper() == "OVERDUE" and rem > 0
                rlist = _demo_residents(int(d["apartment_id"]))
                all_recs.append(
                    {
                        "due_id": int(d["id"]),
                        "block_id": b_id,
                        "block_name": str(d["block_name"]),
                        "apartment_id": int(d["apartment_id"]),
                        "apartment_number": str(d["apartment_number"]),
                        "floor": int(apt.get("floor", 1)),
                        "resident_names": ", ".join(rlist) if rlist else "Atanmamış",
                        "resident_list": rlist,
                        "period": str(d["period"]),
                        "due_date": str(d["due_date"]),
                        "amount_kurus": amt,
                        "paid_kurus": paid,
                        "remaining_kurus": rem,
                        "status": str(d["status"]),
                        "payment_tier": tier,
                        "is_overdue": is_ov,
                    }
                )

            blocks_out: list[dict[str, Any]] = []
            for blk in self._demo.blocks:
                b_id = int(blk["id"])
                b_recs = [r for r in all_recs if r["block_id"] == b_id]
                b_dues = sum(r["amount_kurus"] for r in b_recs)
                b_paid = sum(r["paid_kurus"] for r in b_recs)
                b_rem = b_dues - b_paid
                rate_s = f"{(b_paid / b_dues * 100):.2f}" if b_dues > 0 else None
                apt_groups: dict[int, list[dict[str, Any]]] = {}
                for r in b_recs:
                    apt_groups.setdefault(r["apartment_id"], []).append(r)
                p_cnt = pt_cnt = u_cnt = ov_cnt = 0
                for grp in apt_groups.values():
                    g_amt = sum(x["amount_kurus"] for x in grp)
                    g_paid = sum(x["paid_kurus"] for x in grp)
                    if g_amt - g_paid <= 0:
                        p_cnt += 1
                    elif g_paid > 0:
                        pt_cnt += 1
                    else:
                        u_cnt += 1
                    if any(x["is_overdue"] for x in grp):
                        ov_cnt += 1
                blocks_out.append(
                    {
                        "block_id": b_id,
                        "block_name": str(blk["name"]),
                        "active": bool(blk.get("active", True)),
                        "active_apartments_count": sum(
                            1 for a in self._demo.apartments if int(a["block_id"]) == b_id and a.get("active", True)
                        ),
                        "billed_apartments_count": len(apt_groups),
                        "total_dues_kurus": b_dues,
                        "collected_kurus": b_paid,
                        "remaining_kurus": b_rem,
                        "collection_rate_percent": rate_s,
                        "collection_rate_display": f"%{rate_s.replace('.', ',')}" if rate_s else "N/A",
                        "paid_apartments_count": p_cnt,
                        "partial_apartments_count": pt_cnt,
                        "unpaid_apartments_count": u_cnt,
                        "overdue_apartments_count": ov_cnt,
                        "dues_record_count": len(b_recs),
                    }
                )

            s_dues = sum(b["total_dues_kurus"] for b in blocks_out)
            s_paid = sum(b["collected_kurus"] for b in blocks_out)
            s_rate = f"{(s_paid / s_dues * 100):.2f}" if s_dues > 0 else None
            filtered = list(all_recs)
            if block_id is not None:
                filtered = [r for r in filtered if r["block_id"] == int(block_id)]
            if payment_tier:
                filtered = [r for r in filtered if r["payment_tier"] == payment_tier.upper()]
            if overdue_only:
                filtered = [r for r in filtered if r["is_overdue"]]
            if status:
                st_u = status.upper()
                if st_u == "PAID":
                    filtered = [r for r in filtered if r["payment_tier"] == "FULL"]
                elif st_u == "PARTIAL":
                    filtered = [r for r in filtered if r["payment_tier"] == "PARTIAL"]
                elif st_u == "UNPAID":
                    filtered = [r for r in filtered if r["payment_tier"] == "NONE"]
                elif st_u == "OVERDUE":
                    filtered = [r for r in filtered if r["is_overdue"]]
            if search and search.strip():
                q = search.strip().lower()
                filtered = [
                    r
                    for r in filtered
                    if q in f"{r['resident_names']} {r['block_name']} {r['apartment_number']}".lower()
                ]

            return {
                "period": period or None,
                "selected_block_id": block_id,
                "available_periods": available_periods,
                "block_expense_supported": False,
                "site_summary": {
                    "total_dues_kurus": s_dues,
                    "collected_dues_kurus": s_paid,
                    "remaining_debt_kurus": s_dues - s_paid,
                    "collection_rate_percent": s_rate,
                    "collection_rate_display": f"%{s_rate.replace('.', ',')}" if s_rate else "N/A",
                    "total_blocks_count": len(blocks_out),
                    "billed_apartments_count": sum(b["billed_apartments_count"] for b in blocks_out),
                    "paid_apartments_count": sum(b["paid_apartments_count"] for b in blocks_out),
                    "partial_apartments_count": sum(b["partial_apartments_count"] for b in blocks_out),
                    "unpaid_apartments_count": sum(b["unpaid_apartments_count"] for b in blocks_out),
                    "overdue_apartments_count": sum(b["overdue_apartments_count"] for b in blocks_out),
                    "dues_record_count": len(all_recs),
                },
                "blocks": blocks_out,
                "records_total": len(filtered),
                "limit": limit,
                "offset": offset,
                "records": filtered[offset : offset + limit],
            }

        params: dict[str, Any] = {
            "period": period,
            "block_id": block_id,
            "payment_tier": payment_tier,
            "status": status,
            "search": search.strip() if search and search.strip() else None,
            "limit": int(limit),
            "offset": int(offset),
        }
        if overdue_only:
            params["overdue_only"] = "true"
        return self._request("GET", "/admin/analytics/dues", params=params)

    # ------------------------------------------------------------------
    # İletişim Modülü (Arıza / Talep ve Duyurular)
    # ------------------------------------------------------------------

    def list_tickets(self, status: str | None = None) -> list[dict[str, Any]]:
        if self.demo_mode:
            items = list(self._demo.tickets)
            if status:
                items = [t for t in items if t["status"] == status]
            return items
        return self._request("GET", "/tickets", params={"status": status})

    def create_ticket(
        self,
        category: str,
        title: str,
        description: str,
        apartment_id: int | None = None,
    ) -> dict[str, Any]:
        if self.demo_mode:
            item = {
                "id": len(self._demo.tickets) + 1,
                "apartment_id": apartment_id or 1,
                "block_name": "A Blok",
                "apartment_number": "1",
                "user_id": 2,
                "resident_name": "Ayşe Demo",
                "category": category.strip(),
                "title": title.strip(),
                "description": description.strip(),
                "status": "OPEN",
                "admin_note": None,
                "created_at": "2026-12-13T12:00:00Z",
                "updated_at": "2026-12-13T12:00:00Z",
            }
            self._demo.tickets.insert(0, item)
            return item
        payload: dict[str, Any] = {
            "category": category.strip(),
            "title": title.strip(),
            "description": description.strip(),
        }
        if apartment_id is not None:
            payload["apartment_id"] = int(apartment_id)
        return self._request("POST", "/tickets", json_body=payload)

    def update_ticket(
        self,
        ticket_id: int,
        *,
        status: str | None = None,
        admin_note: str | None = None,
    ) -> dict[str, Any]:
        if self.demo_mode:
            for t in self._demo.tickets:
                if t["id"] == ticket_id:
                    if status is not None:
                        t["status"] = status
                    if admin_note is not None:
                        t["admin_note"] = admin_note
                    return t
            raise ApiError(404, "TICKET_NOT_FOUND", "Talep kaydı bulunamadı.")
        payload: dict[str, Any] = {}
        if status is not None:
            payload["status"] = status
        if admin_note is not None:
            payload["admin_note"] = admin_note
        return self._request("PATCH", f"/tickets/{ticket_id}", json_body=payload)

    def list_announcements(self) -> list[dict[str, Any]]:
        if self.demo_mode:
            return list(self._demo.announcements)
        return self._request("GET", "/announcements")

    def create_announcement(self, title: str, content: str) -> dict[str, Any]:
        if self.demo_mode:
            item = {
                "id": len(self._demo.announcements) + 1,
                "title": title.strip(),
                "content": content.strip(),
                "created_by": 1,
                "created_by_name": "Yönetici Demo",
                "created_at": "2026-12-13T12:00:00Z",
            }
            self._demo.announcements.insert(0, item)
            return item
        return self._request(
            "POST",
            "/announcements",
            json_body={"title": title.strip(), "content": content.strip()},
        )
