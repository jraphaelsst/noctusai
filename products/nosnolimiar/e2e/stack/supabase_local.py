"""The one stand-in of the journeys: a local server that speaks Supabase's three HTTP surfaces.

    /rest/v1     rest.py -- PostgREST's language over the real Postgres, as the token's role
    /auth/v1     GoTrue's: accounts, passwords, sessions, PKCE, refresh, e-mail links (kept in the same database)
    /storage/v1  files on local disk, private buckets, short-lived signed links

Nothing is ever sent: an e-mail lands in `GET /_caixa`, which the journeys read. `GET /_relatorio` lists every request this
server refused because it does not know it. Sign-in tokens carry `amr` the way GoTrue writes it: `password`, `oauth`, and for an
e-mailed link opened under PKCE the kind of link (`email/signup`, `recovery`, `magiclink`); without PKCE any link is `otp`.
A refresh keeps the original entry and its time.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import jwt
import psycopg2
import psycopg2.extras
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from fila import Fila
from rest import Rest, RestError, Unsupported

TOKEN_SECONDS = 3600
SIGNED = "HS256"


class AuthError(Exception):
    def __init__(self, status: int, code: str, msg: str) -> None:
        self.status, self.code, self.msg = status, code, msg


class Auth:
    def __init__(self, dsn: str, secret: str, url: str) -> None:
        self._pool = Fila(6, dsn)
        self.secret, self.url = secret, url
        self.mail: list[dict] = []
        self._otps: dict[str, tuple[str, str]] = {}

    def db(self, query: str, *args: Any) -> list[dict]:
        con = self._pool.getconn()
        try:
            with con, con.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SET search_path TO auth, extensions, public")
                cur.execute(query, args)
                return [dict(r) for r in cur.fetchall()] if cur.description else []
        finally:
            self._pool.putconn(con)

    # -- tokens -----------------------------------------------------------------------------------------
    def key(self, role: str) -> str:
        return jwt.encode({"role": role, "iss": "supabase", "iat": int(time.time()), "exp": int(time.time()) + 10 * 24 * 3600}, self.secret, SIGNED)

    def claims(self, token: str) -> dict:
        return jwt.decode(token, self.secret, algorithms=[SIGNED], options={"verify_aud": False})

    def user_of(self, token: str) -> tuple[dict, dict]:
        try:
            claims = self.claims(token)
        except jwt.PyJWTError as exc:
            raise AuthError(403, "bad_jwt", f"invalid JWT: {exc}") from None
        if "sub" not in claims:
            raise AuthError(403, "bad_jwt", "invalid claim: missing sub claim")
        if not self.db("SELECT 1 FROM sessions WHERE id = %s", claims["session_id"]):
            raise AuthError(403, "session_not_found", "Session from session_id claim in JWT does not exist")
        return self.user(claims["sub"]), claims

    # -- people -----------------------------------------------------------------------------------------
    def user(self, uid: str) -> dict:
        found = self.db("SELECT * FROM users WHERE id = %s", uid)
        if not found:
            raise AuthError(404, "user_not_found", "User not found")
        u = found[0]
        identities = self.db("SELECT * FROM identities WHERE user_id = %s ORDER BY created_at", uid)
        providers = [i["provider"] for i in identities]
        return {
            "id": str(u["id"]), "aud": "authenticated", "role": "authenticated", "email": u["email"], "phone": u["phone"] or "",
            "email_confirmed_at": u["email_confirmed_at"], "confirmed_at": u["email_confirmed_at"], "last_sign_in_at": u["last_sign_in_at"],
            "app_metadata": {**(u["raw_app_meta_data"] or {}), "provider": (providers or ["email"])[0], "providers": providers},
            "user_metadata": u["raw_user_meta_data"] or {}, "created_at": u["created_at"], "updated_at": u["updated_at"], "is_anonymous": False,
            "identities": [{"identity_id": str(i["id"]), "id": str(uid), "user_id": str(uid), "identity_data": i["identity_data"] or {}, "provider": i["provider"],
                            "created_at": i["created_at"], "last_sign_in_at": i["last_sign_in_at"], "updated_at": i["created_at"]} for i in identities],
        }

    def create(self, email: str, password: str, meta: dict, *, confirmed: bool) -> dict:
        uid = self.db("INSERT INTO users (email, encrypted_password, raw_user_meta_data, email_confirmed_at, aud, role) VALUES (lower(%s), "
                      "crypt(%s, gen_salt('bf', 6)), %s, %s, 'authenticated', 'authenticated') RETURNING id",
                      email, password, json.dumps(meta), datetime.now(timezone.utc) if confirmed else None)[0]["id"]
        self.db("INSERT INTO identities (user_id, provider, identity_data) VALUES (%s, 'email', %s)", uid, json.dumps({"email": email, "sub": str(uid)}))
        return self.user(uid)

    def change(self, uid: str, body: dict) -> dict:
        self.user(uid)
        if body.get("password"):
            if len(body["password"]) < 8:
                raise AuthError(422, "weak_password", "Password should be at least 8 characters.")
            self.db("UPDATE users SET encrypted_password = crypt(%s, gen_salt('bf', 6)) WHERE id = %s", body["password"], uid)
        for wire, column in (("user_metadata", "raw_user_meta_data"), ("data", "raw_user_meta_data"), ("app_metadata", "raw_app_meta_data")):
            if body.get(wire) is not None:
                self.db(f"UPDATE users SET {column} = coalesce({column}, '{{}}') || %s, updated_at = now() WHERE id = %s", json.dumps(body[wire]), uid)
        if body.get("email_confirm"):
            self.db("UPDATE users SET email_confirmed_at = coalesce(email_confirmed_at, now()) WHERE id = %s", uid)
        return self.user(uid)

    # -- sessions ---------------------------------------------------------------------------------------
    def open(self, uid: str, method: str) -> dict:
        amr = [{"method": method, "timestamp": int(time.time())}]
        sid = self.db("INSERT INTO sessions (user_id, amr) VALUES (%s, %s) RETURNING id", uid, json.dumps(amr))[0]["id"]
        self.db("UPDATE users SET last_sign_in_at = now() WHERE id = %s", uid)
        return self.issue(uid, str(sid), amr)

    def issue(self, uid: str, sid: str, amr: list) -> dict:
        user, now = self.user(uid), int(time.time())
        token = jwt.encode({
            "iss": f"{self.url}/auth/v1", "sub": str(uid), "aud": "authenticated", "exp": now + TOKEN_SECONDS, "iat": now, "email": user["email"], "phone": "",
            "app_metadata": user["app_metadata"], "user_metadata": user["user_metadata"], "role": "authenticated", "aal": "aal1", "amr": amr,
            "session_id": sid, "is_anonymous": False,
        }, self.secret, SIGNED)
        refresh = secrets.token_urlsafe(12)
        self.db("INSERT INTO refresh_tokens (token, user_id, session_id) VALUES (%s, %s, %s)", refresh, str(uid), sid)
        return {"access_token": token, "token_type": "bearer", "expires_in": TOKEN_SECONDS, "expires_at": now + TOKEN_SECONDS, "refresh_token": refresh, "user": user}

    def refresh(self, token: str) -> dict:
        row = self.db("SELECT r.revoked, s.id, s.user_id, s.amr FROM refresh_tokens r JOIN sessions s ON s.id = r.session_id WHERE r.token = %s", token)
        if not row or row[0]["revoked"]:
            raise AuthError(400, "refresh_token_not_found", "Invalid Refresh Token: Refresh Token Not Found")
        self.db("UPDATE refresh_tokens SET revoked = true WHERE token = %s", token)
        return self.issue(str(row[0]["user_id"]), str(row[0]["id"]), row[0]["amr"])

    def by_password(self, email: str, password: str) -> dict:
        row = self.db("SELECT id, email_confirmed_at FROM users WHERE email = lower(%s) AND encrypted_password = crypt(%s, encrypted_password)", email, password)
        if not row:
            raise AuthError(400, "invalid_credentials", "Invalid login credentials")
        if not row[0]["email_confirmed_at"]:
            raise AuthError(400, "email_not_confirmed", "Email not confirmed")
        return self.open(str(row[0]["id"]), "password")

    # -- e-mailed links -----------------------------------------------------------------------------------
    def send(self, kind: str, uid: str, email: str, redirect_to: str, challenge: Optional[str]) -> None:
        token = secrets.token_hex(20)
        # in the table GoTrue uses, so that a credential reset really kills it; a newer link of the same kind replaces the last
        self.db("DELETE FROM one_time_tokens WHERE user_id = %s AND token_type = %s", uid, kind)
        self.db("INSERT INTO one_time_tokens (user_id, token_type, token_hash, relates_to, challenge) VALUES (%s, %s, %s, %s, %s)", uid, kind, token, email, challenge)
        link = f"{self.url}/auth/v1/verify?token={token}&type={kind}&redirect_to={redirect_to}"
        self.mail.append({"para": email, "tipo": kind, "link": link})

    def follow(self, token: str, redirect_to: str) -> str:
        row = self.db("DELETE FROM one_time_tokens WHERE token_hash = %s AND created_at > now() - make_interval(secs => %s) RETURNING user_id, token_type, challenge", token, TOKEN_SECONDS)
        if not row:
            return f"{redirect_to}?error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired"
        uid, kind, challenge = str(row[0]["user_id"]), row[0]["token_type"], row[0]["challenge"]
        self.db("UPDATE users SET email_confirmed_at = coalesce(email_confirmed_at, now()) WHERE id = %s", uid)
        if not challenge:
            s = self.open(uid, "otp")
            return f"{redirect_to}#access_token={s['access_token']}&refresh_token={s['refresh_token']}&expires_in={TOKEN_SECONDS}&token_type=bearer&type={kind}"
        code = str(uuid.uuid4())
        self.db("INSERT INTO flow_state (user_id, auth_code, challenge, method) VALUES (%s, %s, %s, %s)", uid, code, challenge, {"signup": "email/signup"}.get(kind, kind))
        return f"{redirect_to}?code={code}"

    def mint_link(self, email: str, kind: str) -> dict:
        """`admin/generate_link`: core's bridge asks for a one-time code this way and spends it at once (`spend_otp`)."""
        row = self.db("SELECT id FROM users WHERE email = lower(%s)", email)
        if not row:
            raise AuthError(404, "user_not_found", "User with this email not found")
        otp, token = f"{secrets.randbelow(10**6):06d}", secrets.token_hex(20)
        self._otps[email.lower()] = (otp, str(row[0]["id"]))
        return {**self.user(str(row[0]["id"])), "action_link": f"{self.url}/auth/v1/verify?token={token}&type={kind}", "email_otp": otp,
                "hashed_token": token, "verification_type": kind, "redirect_to": self.url}

    def spend_otp(self, email: str, otp: str) -> dict:
        held = self._otps.pop(email.lower(), None)
        if not held or held[0] != otp:
            raise AuthError(403, "otp_expired", "Token has expired or is invalid")
        return self.open(held[1], "otp")

    def exchange(self, code: str, verifier: str) -> dict:
        flow = next(iter(self.db("SELECT * FROM flow_state WHERE auth_code = %s", code)), None)
        digest = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        if not flow:
            raise AuthError(404, "flow_state_not_found", "invalid flow state, no valid flow state found")
        if digest != flow["challenge"]:
            raise AuthError(400, "bad_code_verifier", "code challenge does not match previously saved code verifier")
        self.db("DELETE FROM flow_state WHERE id = %s", flow["id"])
        return self.open(str(flow["user_id"]), flow["method"])


def criar(dsn: str, secret: str, url: str, publishable: str, files: Path, schemas: tuple[str, ...]) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], expose_headers=["*"])
    auth, rest, unknown = Auth(dsn, secret, url), Rest(dsn, schemas), []
    app.state.auth = auth

    def bearer(request: Request) -> str:
        given = (request.headers.get("authorization") or "").removeprefix("Bearer ").strip() or request.headers.get("apikey", "")
        return auth.key("anon") if given in ("", publishable) else given

    def as_service(request: Request) -> None:
        try:
            role = auth.claims(bearer(request)).get("role")
        except jwt.PyJWTError:
            role = None
        if role != "service_role":
            raise AuthError(403, "not_admin", "User not allowed")

    async def body_of(request: Request) -> dict:
        raw = await request.body()
        return json.loads(raw) if raw else {}

    def answer(value: Any, status: int = 200) -> Response:
        return Response(json.dumps(value, default=lambda v: v.isoformat() if isinstance(v, datetime) else str(v)), status, media_type="application/json")

    @app.exception_handler(AuthError)
    async def _auth_error(_: Request, exc: AuthError) -> Response:
        return JSONResponse({"code": exc.status, "error_code": exc.code, "msg": exc.msg}, exc.status, headers={"x-sb-error-code": exc.code})

    @app.exception_handler(RestError)
    async def _rest_error(_: Request, exc: RestError) -> Response:
        return JSONResponse(exc.body, exc.status)

    @app.get("/_caixa")
    async def inbox() -> list:
        return auth.mail

    @app.get("/_relatorio")
    async def report() -> list:
        return unknown

    @app.get("/_saude")
    async def health() -> dict:
        return {"ok": True}

    # ---- auth ------------------------------------------------------------------------------------------
    @app.get("/auth/v1/settings")
    async def settings() -> dict:
        return {"external": {"email": True, "google": False}, "disable_signup": False, "mailer_autoconfirm": False}

    @app.post("/auth/v1/signup")
    async def signup(request: Request) -> Response:
        b = await body_of(request)
        if len(b.get("password") or "") < 8:
            raise AuthError(422, "weak_password", "Password should be at least 8 characters.")
        known = await run_in_threadpool(auth.db, "SELECT id, email_confirmed_at FROM users WHERE email = lower(%s)", b["email"])
        if known and known[0]["email_confirmed_at"]:
            # GoTrue does not say the address is taken: a made-up user with no identity
            return answer({"id": str(uuid.uuid4()), "aud": "authenticated", "role": "", "email": b["email"], "app_metadata": {"provider": "email", "providers": ["email"]},
                           "user_metadata": {}, "identities": [], "created_at": datetime.now(timezone.utc), "confirmation_sent_at": datetime.now(timezone.utc)})
        user = auth.user(known[0]["id"]) if known else await run_in_threadpool(lambda: auth.create(b["email"], b["password"], b.get("data") or {}, confirmed=False))
        auth.send("signup", user["id"], b["email"], request.query_params.get("redirect_to", ""), b.get("code_challenge"))
        return answer({**user, "confirmation_sent_at": datetime.now(timezone.utc)})

    @app.post("/auth/v1/resend")
    @app.post("/auth/v1/recover")
    async def mail_again(request: Request) -> Response:
        b = await body_of(request)
        kind = "recovery" if request.url.path.endswith("recover") else b.get("type", "signup")
        for row in await run_in_threadpool(auth.db, "SELECT id FROM users WHERE email = lower(%s)", b["email"]):
            auth.send(kind, str(row["id"]), b["email"], request.query_params.get("redirect_to", ""), b.get("code_challenge"))
        return answer({})

    @app.get("/auth/v1/verify")
    async def verify(token: str, redirect_to: str) -> Response:
        return RedirectResponse(await run_in_threadpool(auth.follow, token, redirect_to), 303)

    @app.post("/auth/v1/verify")
    async def verify_code(request: Request) -> Response:
        b = await body_of(request)
        return answer(await run_in_threadpool(auth.spend_otp, b["email"], b["token"]))

    @app.post("/auth/v1/admin/generate_link")
    async def generate_link(request: Request) -> Response:
        as_service(request)
        b = await body_of(request)
        return answer(await run_in_threadpool(auth.mint_link, b["email"], b["type"]))

    @app.post("/auth/v1/token")
    async def token(request: Request, grant_type: str) -> Response:
        b = await body_of(request)
        if grant_type == "password":
            return answer(await run_in_threadpool(auth.by_password, b["email"], b["password"]))
        if grant_type == "refresh_token":
            return answer(await run_in_threadpool(auth.refresh, b["refresh_token"]))
        if grant_type == "pkce":
            return answer(await run_in_threadpool(auth.exchange, b["auth_code"], b["code_verifier"]))
        raise AuthError(400, "validation_failed", "unsupported grant type")

    @app.get("/auth/v1/user")
    async def me(request: Request) -> Response:
        return answer((await run_in_threadpool(auth.user_of, bearer(request)))[0])

    @app.put("/auth/v1/user")
    async def change_me(request: Request) -> Response:
        b = await body_of(request)
        user, _ = await run_in_threadpool(auth.user_of, bearer(request))
        return answer(await run_in_threadpool(auth.change, user["id"], b))

    @app.post("/auth/v1/logout")
    async def logout(request: Request, scope: str = "global") -> Response:
        _, claims = await run_in_threadpool(auth.user_of, bearer(request))
        which = {"global": "user_id = %s", "local": "user_id = %s AND id = %s", "others": "user_id = %s AND id <> %s"}[scope]
        args = (claims["sub"],) if scope == "global" else (claims["sub"], claims["session_id"])
        await run_in_threadpool(auth.db, f"DELETE FROM sessions WHERE {which}", *args)
        return Response(status_code=204)

    @app.api_route("/auth/v1/admin/users/{uid}", methods=["GET", "PUT", "DELETE"])
    async def admin_user(uid: str, request: Request) -> Response:
        as_service(request)
        if request.method == "GET":
            return answer(await run_in_threadpool(auth.user, uid))
        if request.method == "PUT":
            return answer(await run_in_threadpool(auth.change, uid, await body_of(request)))
        await run_in_threadpool(auth.user, uid)
        await run_in_threadpool(auth.db, "DELETE FROM users WHERE id = %s", uid)
        return answer({})

    @app.post("/auth/v1/admin/users")
    async def admin_create(request: Request) -> Response:
        as_service(request)
        b = await body_of(request)
        return answer(await run_in_threadpool(lambda: auth.create(b["email"], b["password"], b.get("user_metadata") or {}, confirmed=bool(b.get("email_confirm")))))

    # ---- storage ---------------------------------------------------------------------------------------
    def stored(bucket: str, name: str) -> Path:
        path = (files / bucket / name).resolve()
        if not path.is_relative_to((files / bucket).resolve()):
            raise RestError(400, "InvalidKey", "Invalid key")
        return path

    @app.post("/storage/v1/object/sign/{bucket}/{name:path}")
    async def sign(bucket: str, name: str, request: Request) -> Response:
        as_service(request)
        if not stored(bucket, name).is_file():
            return JSONResponse({"statusCode": "404", "error": "not_found", "message": "Object not found"}, 400)
        t = jwt.encode({"url": f"{bucket}/{name}", "exp": int(time.time()) + int((await body_of(request))["expiresIn"])}, secret, SIGNED)
        return answer({"signedURL": f"/object/sign/{bucket}/{name}?token={t}"})

    @app.get("/storage/v1/object/sign/{bucket}/{name:path}")
    async def signed(bucket: str, name: str, token: str = "") -> Response:
        try:
            ok = jwt.decode(token, secret, algorithms=[SIGNED])["url"] == f"{bucket}/{name}"
        except (jwt.PyJWTError, KeyError):
            ok = False
        path = stored(bucket, name)
        if not ok or not path.is_file():
            return JSONResponse({"statusCode": "400", "error": "InvalidJWT", "message": "invalid or expired link"}, 400)
        return Response(path.read_bytes(), media_type=path.with_name(path.name + ".tipo").read_text())

    @app.post("/storage/v1/object/list/{bucket}")
    async def listing(bucket: str, request: Request) -> Response:
        as_service(request)
        folder = stored(bucket, (await body_of(request)).get("prefix") or ".")
        return answer([{"name": p.name, "id": None if p.is_dir() else str(uuid.uuid5(uuid.NAMESPACE_URL, str(p))), "metadata": None if p.is_dir() else {"size": p.stat().st_size}}
                       for p in sorted(folder.glob("*")) if p.suffix != ".tipo"] if folder.is_dir() else [])

    @app.api_route("/storage/v1/object/{bucket}/{name:path}", methods=["POST", "PUT", "GET"])
    async def put(bucket: str, name: str, request: Request) -> Response:
        as_service(request)
        path = stored(bucket, name)
        if request.method == "GET":
            return Response(path.read_bytes()) if path.is_file() else JSONResponse({"statusCode": "404", "error": "not_found", "message": "Object not found"}, 400)
        rule = await run_in_threadpool(auth.db, "SELECT file_size_limit, allowed_mime_types FROM storage.buckets WHERE id = %s", bucket)
        if not rule:
            return JSONResponse({"statusCode": "404", "error": "Bucket not found", "message": "Bucket not found"}, 400)
        if (request.headers.get("content-type") or "").startswith("multipart/"):
            part = next(v for v in (await request.form()).values() if hasattr(v, "read"))
            data, kind = await part.read(), part.content_type
        else:
            data, kind = await request.body(), request.headers.get("content-type", "application/octet-stream")
        if rule[0]["allowed_mime_types"] and kind not in rule[0]["allowed_mime_types"]:
            return JSONResponse({"statusCode": "415", "error": "invalid_mime_type", "message": f"mime type {kind} is not supported"}, 400)
        if rule[0]["file_size_limit"] and len(data) > rule[0]["file_size_limit"]:
            return JSONResponse({"statusCode": "413", "error": "Payload too large", "message": "The object exceeded the maximum allowed size"}, 400)
        if path.exists() and request.method == "POST" and request.headers.get("x-upsert") != "true":
            return JSONResponse({"statusCode": "409", "error": "Duplicate", "message": "The resource already exists"}, 400)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.with_name(path.name + ".tipo").write_text(kind)
        return answer({"Key": f"{bucket}/{name}", "Id": str(uuid.uuid4())})

    @app.delete("/storage/v1/object/{bucket}")
    async def remove(bucket: str, request: Request) -> Response:
        as_service(request)
        gone = []
        for name in (await body_of(request)).get("prefixes", []):
            path = stored(bucket, name)
            if path.is_file():
                path.unlink()
                path.with_name(path.name + ".tipo").unlink(missing_ok=True)
                gone.append({"name": name, "bucket_id": bucket})
        return answer(gone)

    # ---- rest ------------------------------------------------------------------------------------------
    @app.api_route("/rest/v1/{name:path}", methods=["GET", "HEAD", "POST", "PATCH", "DELETE"])
    async def data(name: str, request: Request) -> Response:
        prefer, single = request.headers.get("prefer", ""), "pgrst.object" in request.headers.get("accept", "")
        reading = request.method in ("GET", "HEAD")
        schema = request.headers.get("accept-profile" if reading else "content-profile") or "public"
        try:
            claims = auth.claims(bearer(request))
        except jwt.PyJWTError as exc:
            raise RestError(401, "PGRST301", str(exc)) from None
        params = list(request.query_params.multi_items())
        raw = await request.body()
        sent = json.loads(raw) if raw else {}
        status, headers, rows = 200, {}, None
        wants = "return=representation" in prefer
        try:
            if name.startswith("rpc/"):
                args = dict(params) if reading else sent
                value, is_set = await run_in_threadpool(rest.call, schema, name[4:], [] if reading else params, claims, args)
                if not (single and is_set):
                    return Response(status_code=204) if value is None and not is_set else answer(value)
                rows = value
            elif reading:
                asked = re.fullmatch(r"(\d+)-(\d*)", request.headers.get("range", ""))
                bounds = (int(asked[1]), int(asked[2]) - int(asked[1]) + 1 if asked[2] else None) if asked else None
                rows, total = await run_in_threadpool(rest.read, schema, name, params, claims, "count=exact" in prefer, bounds)
                headers["Content-Range"] = f"{f'0-{len(rows) - 1}' if rows else '*'}/{'*' if total is None else total}"
            elif request.method == "POST":
                rows = await run_in_threadpool(rest.insert, schema, name, params, claims, sent, prefer, wants)
                status = 201
            elif request.method == "PATCH":
                rows = await run_in_threadpool(rest.update, schema, name, params, claims, sent, wants)
            else:
                rows = await run_in_threadpool(rest.delete, schema, name, params, claims, wants)
        except Unsupported as exc:
            unknown.append(f"{request.method} {schema}.{name}: {exc}")
            return JSONResponse({"code": "LOCAL501", "message": f"the local Supabase does not know this: {exc}", "details": None, "hint": None}, 501)
        if not reading and not name.startswith("rpc/") and not wants:
            return Response(status_code=201 if request.method == "POST" else 204)
        if single:
            if len(rows) != 1:
                raise RestError(406, "PGRST116", "Cannot coerce the result to a single JSON object", f"The result contains {len(rows)} rows")
            return answer(rows[0], status)
        return Response(status_code=status, headers=headers) if request.method == "HEAD" else JSONResponse(rows, status, headers=headers)

    @app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    async def other(path: str, request: Request) -> Response:
        unknown.append(f"{request.method} /{path}")
        return JSONResponse({"message": "the local Supabase does not have this route"}, 404)

    return app
