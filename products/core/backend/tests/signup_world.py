"""A small GoTrue + Resend + transition-log world for the sign-up confirmation tests.

`FakeGoTrue` answers the way Supabase Auth does for the calls core makes (create, update, password
sign-in, unconfirmed accounts refused with `email_not_confirmed` ONLY after a right password), so a
test asserts on "who can sign in with which password", never on which method was called.
"""
from __future__ import annotations

import re
import uuid
from types import SimpleNamespace
from typing import Any, Optional

from gotrue.errors import AuthApiError

from app.services.lifecycle_logs import SIGNUP_REQUEST_LOG
from tests.lifecycle_fakes import MockDbTransitionLog

LINK_RE = re.compile(r'href="([^"]*/confirmar-email#token=([^"]+))"')


class FakeGoTrue:
    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        #: Raised by the next `create_user` / `sign_in_with_password` (an outage), once.
        self.fail_next: Optional[Exception] = None
        self.admin = SimpleNamespace(create_user=self._create, update_user_by_id=self._update)

    def _maybe_fail(self) -> None:
        exc, self.fail_next = self.fail_next, None
        if exc is not None:
            raise exc

    def by_email(self, email: str) -> Optional[dict[str, Any]]:
        return next((u for u in self.users.values() if u["email"] == email.lower()), None)

    def seed(self, email: str, *, password: Optional[str], confirmed: bool, metadata: Optional[dict] = None) -> str:
        uid = str(uuid.uuid4())
        self.users[uid] = {"id": uid, "email": email.lower(), "password": password, "confirmed": confirmed,
                           "user_metadata": dict(metadata or {})}
        return uid

    def _response(self, user: dict[str, Any]) -> SimpleNamespace:
        return SimpleNamespace(user=SimpleNamespace(id=user["id"], email=user["email"],
                                                    user_metadata=user["user_metadata"]))

    def _create(self, attrs: dict[str, Any]) -> SimpleNamespace:
        self._maybe_fail()
        if self.by_email(attrs["email"]):
            raise AuthApiError("A user with this email address has already been registered", 422, "email_exists")
        uid = self.seed(attrs["email"], password=attrs.get("password"), confirmed=bool(attrs.get("email_confirm")),
                        metadata=attrs.get("user_metadata"))
        return self._response(self.users[uid])

    def _update(self, uid: str, attrs: dict[str, Any]) -> SimpleNamespace:
        self._maybe_fail()
        user = self.users[uid]
        if "password" in attrs:
            user["password"] = attrs["password"]
        if attrs.get("email_confirm"):
            user["confirmed"] = True
        for key, value in (attrs.get("user_metadata") or {}).items():
            if value is None:
                user["user_metadata"].pop(key, None)
            else:
                user["user_metadata"][key] = value
        return self._response(user)

    def sign_in_with_password(self, creds: dict[str, Any]) -> SimpleNamespace:
        self._maybe_fail()
        user = self.by_email(creds["email"])
        if not user or not user["password"] or user["password"] != creds["password"]:
            raise AuthApiError("Invalid login credentials", 400, "invalid_credentials")
        if not user["confirmed"]:
            raise AuthApiError("Email not confirmed", 400, "email_not_confirmed")
        return SimpleNamespace(user=SimpleNamespace(id=user["id"], email=user["email"]),
                               session=SimpleNamespace(access_token=f"at-{user['id']}", refresh_token="rt"))


class Outbox:
    """The mail boundary (an `EmailSender`): keeps what was sent; can be told to fail."""

    def __init__(self) -> None:
        self.sent: list[Any] = []
        self.failing = False

    async def send(self, email: Any) -> Any:
        if self.failing:
            raise RuntimeError("provider down")
        self.sent.append(email)
        return SimpleNamespace(message_id="m")

    def confirmations(self, to: Optional[str] = None) -> list[Any]:
        return [m for m in self.sent if LINK_RE.search(m.html) and (to is None or list(m.to) == [to])]

    def token(self, to: str, index: int = -1) -> str:
        return LINK_RE.search(self.confirmations(to)[index].html).group(2)


class SignupWorld:
    def __init__(self, client: Any, outbox: Outbox) -> None:
        self.http = client
        self.db = client.mock_supabase
        self.auth = FakeGoTrue()
        self.db.auth = self.auth
        self.outbox = outbox
        for table in ("noctus_users", "organizations", "signup_requests", "website_settings", "invitations"):
            self.db.set_table_data(table, [])
        self.log = MockDbTransitionLog(self.db, SIGNUP_REQUEST_LOG)
        self.db.set_rpc_handler("signup_identity", self._identity)

    def _identity(self, params: dict[str, Any]) -> Optional[dict[str, Any]]:
        user = self.auth.by_email(params["p_email"])
        if user is None:
            return None
        return {"user_id": user["id"], "confirmed": user["confirmed"],
                "has_profile": any(p["id"] == user["id"] for p in self.rows("noctus_users")),
                "metadata_keys": sorted(user["user_metadata"])}

    def rows(self, table: str) -> list[dict[str, Any]]:
        return list(self.db.table(table).select("*").execute().data or [])

    def request_row(self, index: int = -1) -> dict[str, Any]:
        return self.rows("signup_requests")[index]

    def patch_request(self, row_id: str, **fields: Any) -> None:
        self.db.table("signup_requests").update(fields).eq("id", row_id).execute()

    def signup(self, email: str = "ana@corp.com", password: str = "senha-da-ana", **extra: Any) -> Any:
        body = {"nome": "ana souza", "email": email, "password": password, "empresa": "Corp Ana", **extra}
        return self.http.post("/api/auth/signup", json=body)

    def confirm(self, token: str, password: str = "senha-da-ana", **extra: Any) -> Any:
        return self.http.post(f"/api/auth/signup/confirmar/{token}", json={"password": password, **extra})

    def inspect(self, token: str) -> Any:
        return self.http.get(f"/api/auth/signup/confirmar/{token}")

    def resend(self, token: str) -> Any:
        return self.http.post(f"/api/auth/signup/reenviar/{token}")

    def login(self, email: str = "ana@corp.com", password: str = "senha-da-ana") -> Any:
        return self.http.post("/api/auth/login", json={"email": email, "password": password})
