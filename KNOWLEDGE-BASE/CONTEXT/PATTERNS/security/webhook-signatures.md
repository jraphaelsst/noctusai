# Webhook signature verification

> Every inbound webhook the platform receives MUST verify its payload's
> origin before any side effect (DB write, queue enqueue, downstream
> API call). Forging a webhook to drive privileged actions is a
> well-trodden attack path and the cost of verification is trivially
> small — there's no engineering excuse for an unsigned receiver.

## The five shapes

Every external webhook fits one of five shapes. Pick the matching pattern
and STOP. Don't roll your own — the helpers in
`noctusai_lib.security.webhook_signatures` cover four of them, the fifth
uses the vendor SDK.

> **Heading corrected 2026-08-18.** It said "four" until the
> `basic_shared_secret` scheme landed with the Grupo OLX receiver and this
> line was not updated — `WebhookScheme` has carried four literals since.
> Counting matters here: a reader who trusts "four" and finds no match for
> a static-credential vendor concludes the library does not cover it, and
> hand-rolls the fifth.

### 1. HMAC-SHA256 with `sha256=…` prefix (Hub-Signature scheme)

**Used by:** Meta Lead Ads (`X-Hub-Signature-256`), GitHub, generic
custom webhooks that follow Hub-Signature.

**Helper:** `verify_hmac_sha256(body, signature, secret)`

**Sample:**
```python
from noctusai_lib.security.webhook_signatures import verify_hmac_sha256

body = await request.body()
sig = request.headers.get("X-Hub-Signature-256", "")
if not verify_hmac_sha256(body, sig, settings.meta_webhook_secret):
    raise HTTPException(401, "invalid signature")
```

### 2. HMAC-SHA256 hex (no algorithm prefix)

**Used by:** internal NoctusAI-to-NoctusAI webhooks (`X-Webhook-Hmac-SHA256`), simple shared-secret schemes. **NOT WAHA** — see
§2b.

**Helper:** `compute_hmac_sha256_hex(body, secret)` (compute then
`hmac.compare_digest` against the header).

**Sample:**
```python
import hmac
from noctusai_lib.security.webhook_signatures import compute_hmac_sha256_hex

body = await request.body()
provided = request.headers.get("X-Webhook-Hmac-SHA256", "")
expected = compute_hmac_sha256_hex(body, settings.waha_webhook_hmac_secret)
if not hmac.compare_digest(expected, provided.strip()):
    raise HTTPException(401, "invalid signature")
```

### 2b. WAHA (`scheme="waha"`)

**Used by:** every WAHA consumer (SW, orbity, community, the seed WhatsApp inbox router). WAHA signs with
`createHmac(algorithm, hmac.key)` over the raw body and sends the hex digest in **`X-Webhook-Hmac`** plus the algorithm in
**`X-Webhook-Hmac-Algorithm`** (default **sha512**). The `sha256_hex` scheme (`X-Webhook-Hmac-SHA256`, sha256) can therefore never
match a real WAHA call — the old claim that it was "WAHA's shape" was wrong (2026-11-03).

**Helper:** `verify_waha_hmac(body, signature_hex, secret, algorithm)` / `webhook_endpoint(scheme="waha")`: algorithm allow-listed to
`sha512 | sha256` (missing = sha512, anything else fails), `hmac.compare_digest`.

### 3. Svix protocol

**Used by:** Resend (and any provider built on Svix's webhook
infrastructure). Three headers: `svix-id`, `svix-timestamp`,
`svix-signature`. Signed payload is `f"{id}.{timestamp}.{body}"`. Secret
is base64-encoded; Resend prefixes it `whsec_`.

**Helper:** `verify_svix_signature(...)` — handles the `whsec_` prefix
strip, base64 decode, multi-version header parsing.

**Sample:**
```python
from noctusai_lib.security.webhook_signatures import verify_svix_signature

body = await request.body()
if not verify_svix_signature(
    svix_id=request.headers.get("svix-id", ""),
    svix_timestamp=request.headers.get("svix-timestamp", ""),
    body=body,
    signature_header=request.headers.get("svix-signature", ""),
    secret=settings.resend_webhook_secret,
):
    raise HTTPException(401, "invalid signature")
```

### 4. Static shared secret in an `Authorization` header

**Used by:** Grupo OLX portal leads (`Basic base64("vivareal:<key>")`),
ImovelWeb / OpenNavent (`Basic base64("noctusai-imovelweb:<key>")` — a
credential **we** choose and register with the vendor).

**Helper:** `webhook_endpoint(scheme="basic_shared_secret", basic_username=…)`

🔴 **This shape does not authenticate the BODY.** There is no signature
over the payload, so anyone holding the secret can send anything, and a
"tampered body" test would assert nothing. The compensations are TLS,
idempotency on the vendor's own event id, and treating the body as a HINT
rather than truth for anything that matters — ImovelWeb can re-fetch a
message by id, and that re-fetch is authoritative.

`basic_username` defaults to Grupo OLX's `vivareal`. A second vendor on
this scheme MUST override it: leaving the default would make the two
receivers accept each other's credential shape, which is nonsense across
unrelated vendors.

### 5. Vendor SDK (Stripe)

Stripe ships its own verifier (`stripe.Webhook.construct_event`) that
also checks the timestamp tolerance. **Use it. Don't wrap it. Don't
reinvent it.**

```python
import stripe
event = stripe.Webhook.construct_event(
    payload=body,
    sig_header=request.headers.get("Stripe-Signature", ""),
    secret=settings.stripe_webhook_secret,
)
```

## Universal rules

- **Verify before parsing.** Read the raw body once, verify, *then*
  parse JSON. Re-encoding parsed JSON changes whitespace and breaks
  the signature.
- **Constant-time compare.** All three lib helpers use
  `hmac.compare_digest` internally so verification time is independent
  of where two signatures diverge — no timing side-channel bug.
  When you compare manually (pattern #2), use `hmac.compare_digest` too.
- **Fail-closed in prod when the secret is unset; bypass only in dev.**
  Dev environments often run the bot without the real provider
  configured, so a dev-context bypass is allowed — loud (WARNING) and
  never silent. In a prod/deploy context an unset secret must REFUSE
  (401) and report degraded on `/api/health` (SW's
  `webhook_hmac_desativado` is the loud-degraded reference,
  `products/social-wiring/backend/app/webhook_hmac.py`).
  **Where the code is today (2026-11-05):** `handle_unsigned_webhook`
  logs CRITICAL in prod and refuses only when `WEBHOOK_REQUIRE_SIGNATURE=1`
  (default OFF — `seed/lib/backend/noctusai_lib/security/webhook_signatures.py:52-87`);
  `predeploy_check` fails when no `*WEBHOOK_HMAC_SECRET` is in the prod env
  snapshot. Flipping the seed default to fail-closed is the open P0
  (`KB § PATTERNS/security/appsec-craft-canon.md` §6, §15 WE-2).

  > **Corrected 2026-11-05.** This rule used to read "Bypass with a WARNING
  > when the secret is unset … and continue" — a fail-open default that
  > contradicted `ai-agent-threat-model.md` ("unsigned refused, strict 401")
  > and OWASP A10:2025. Doctrine now: fail-closed in prod.
- **One secret per provider per environment.** Don't re-use the WAHA
  secret for Meta. Don't share secrets across products. Rotation
  should be a single-product operation.
- **Don't log the secret. Don't log the signature.** Both leak through
  to log aggregators. Log the `svix-id` / payload event type for
  diagnostics; not the signed material.
- **Replay window when the provider sends a timestamp.** Pass it to
  `verify_hmac_sha256(..., timestamp_value=ts)` /
  `verify_hmac_sha256_hex(..., timestamp_value=ts)` or set
  `enforce_replay_window=True` on `verify_svix_signature(...)`.
  Default tolerance is 300s (matches Stripe). Capture-and-replay is
  a real attack against any verified-but-stateless receiver; if the
  provider sends a timestamp, enforce the window.
- **LGPD lens applies after verification.** Verified-but-unparsed
  payloads from Meta / Resend / WhatsApp commonly carry PII (names,
  email addresses, phone numbers, message bodies). Once the body is
  parsed, every downstream write (DB row, audit log, queue payload)
  is a personal-data event under LGPD. Apply the standard checklist:
  documented basis, retention rule, no cross-product spillover, no
  response cache for clinical text. → `KB § PATTERNS/security/lgpd.md`.

## Where the helpers live

- `noctusai_lib.security.webhook_signatures` — canonical home for
  patterns 1, 2, 2b, 3 and 4.
- `noctusai_lib/integrations/payments/webhook_events.py` (`_parse_stripe_event`) —
  the Stripe SDK call (pattern 5); core receives Stripe webhooks through it
  (`billing_webhooks.parse_for_any_mode`).

If you're adding a new webhook receiver and your provider doesn't fit
patterns 1–4 (and isn't Stripe), open a discussion before rolling your
own — the surface area should grow only when a real new pattern shows
up.

---

## The 5-pin compliance contract (formalized 2026-05-09)

**Every webhook receiver MUST satisfy all 5 pins.** The seed ships a
canonical reference at `products/seed/backend/app/routers/webhook_router.py`
+ `tests/routers/test_webhook_router.py` that demonstrates all 5; new
products inherit it via `scaffold_product` and rename per vendor.

| Pin | Rule | Why | Anti-shape |
|---|---|---|---|
| **1** | Use `webhook_endpoint(...)` from `noctusai_lib.security.webhook_signatures` (or Stripe SDK for pattern 5) | One decorator replaces hand-rolled HMAC dance; verification BEFORE any DB work | Hand-rolled `hmac.compare_digest` in the handler body |
| **2** | Per-request `ResolvedSecret` resolver (lambda reads `settings.<vendor>_webhook_secret` at request time) | Honors test-time monkeypatches on `settings`; avoids the import-time-capture trap | `static_secret_resolver(settings.foo_secret)` at module load |
| **3** | `bypass_when_unset=` flag explicitly set — True only where the context is dev; prod refuses an unset secret (fail-closed, see Universal rules) | Boots cleanly before secret is configured; bypass logs a WARNING — never silent | Flag omitted (default False is technically compliant but easy to miss); `True` hard-coded with no dev gate (the seed's current shape — the open P0) |
| **4** | `@limiter.limit(settings.webhook_rate_limit)` decorator | DDOS guard on a public endpoint — every receiver is unauth so rate-limit is the only throttle | No limiter; only the FastAPI default trust |
| **5** | Status-code-pinned tests (`assert resp.status_code == N`) | The keeper detector `check_test_status_assertion` enforces this; substring body checks miss 4xx slips | Asserting only on `resp.json()` / `resp.text` |
| **6** *(proposed 2026-11-05)* | Idempotency: dedup on the provider's event/message id before side effects (seed `noctusai_lib.integrations.whatsapp.dedup` for WhatsApp — DB UNIQUE, fail-safe) | Providers retry and double-deliver (WAHA `message` + `message.any`); a verified duplicate is still a duplicate write / a second LLM turn | Verified-but-stateless receiver |

**Test shape — copy from the seed reference:**

```python
def test_valid_signature_returns_200(self, client, monkeypatch):
    monkeypatch.setattr(settings, "<vendor>_webhook_secret", SECRET)
    body = b'<canonical-event>'
    resp = client.raw().post("/api/webhooks/<vendor>",
        content=body,
        headers={..., "content-type": "application/json"})
    assert resp.status_code == 200

def test_tampered_body_returns_401(...): ...
def test_missing_signature_headers_returns_401(...): ...
def test_unset_secret_bypasses_with_warning(self, client, monkeypatch, caplog):
    # caplog at WARNING level on logger="noctusai_lib.security.webhook_signatures"
    ...
    assert resp.status_code == 200
    assert any("bypass" in r.message.lower() for r in caplog.records)
```

**Stripe carve-out (pattern 5).** Pins 1+2+3 don't apply (Stripe SDK
owns secret resolution); pins 4+5 still apply. The Stripe receiver in
`core/billing.py` was missing pin 4 until 2026-05-09 — fixed inline.

---

## Current adopters

> **Re-checked against `origin/dev` 2026-11-05 (security agent-refinement slice).** Pattern numbers
> realigned to the headings (WAHA = 2b, Stripe = 5; the list predates §2b). Two 🔴 entries below are
> stale and annotated in place: SW WAHA now uses `webhook_endpoint(scheme="waha")` (pin 1 satisfied) and
> the erp Meta secret was fixed 2026-08-03 (`bypass_when_unset=False`). Receivers still hard-coding
> `bypass_when_unset=True` (pin 3 anti-shape under the fail-closed doctrine): seed skeleton
> `products/seed/backend/app/routers/webhook_router.py:81`, igig `lead_webhooks_router.py:123`, erp
> `whatsapp_webhook.py:99`, commerce `webhook_router.py:81`, SW `routers/whatsapp_router.py:1353,1427`.

> **Audited against the tree 2026-08-03.** The previous version of this list
> named `mailing`, `imobi-scheduling` and `media-scheduling` — **none of which
> exist under `products/`**; those surfaces were absorbed into `social-wiring`
> and the list was never updated. It also asserted "all 5 pins" for two
> receivers that do not satisfy them. A compliance list that overstates
> compliance is worse than no list: it is exactly what stops the next author
> from checking. Verify before appending.

- ✅ `core` — Stripe billing webhooks (pattern 5) — pins 4+5 enforced 2026-05-09
  (`app/routers/billing.py`; SDK carve-out, so pins 1–3 are N/A by design)
- ✅ `social-wiring` — Resend (pattern 3), `app/modules/email_marketing/routers/webhooks.py`
  — uses `webhook_endpoint(scheme="svix")`, all applicable pins
- ✅ pin 1, was 🔴 (2026-11-05: now `webhook_endpoint(scheme="waha", bypass_when_unset=True)` at `:1350`/`:1424`; pin 3 open) `social-wiring` — WAHA (pattern 2b), `app/routers/whatsapp_router.py:592`
  — **VIOLATES pin 1**: hand-rolls `hmac.new(...)` + `compare_digest` in
  `_verify_hmac` instead of using the lib factory. Compensating controls
  (opaque per-connection routing token, rate limit) are real, but this is the
  exact anti-shape pin 1 names.
- ✅ was 🔴 (fixed 2026-08-03: App Secret resolver, `bypass_when_unset=False`, `meta_api.py:42-58,376`) `erp-imobiliario` — Meta Lead Ads (pattern 1), `app/routers/meta_api.py:64-71`
  — **VIOLATES pin 2**: `_resolve_meta_secret` returns
  `row.get("webhook_verify_token")` as the HMAC secret. Meta signs
  `X-Hub-Signature-256` with the **App Secret**. Both branches are wrong — no
  matching `meta_config` row ⇒ `secret=None` ⇒ `bypass_when_unset=True`
  accepts unverified traffic; a matching row ⇒ it 401s genuine Meta traffic.
  Currently inert (`erp.meta_config` and `erp.meta_leads` are both empty — it
  was never configured), scheduled for consolidation onto the seed capability.
- ✅ `erp-imobiliario` — WAHA (pattern 2b), `app/routers/whatsapp_webhook.py`
  — uses `webhook_endpoint(...)`; note it has **no dedup**, so the WAHA
  `message`/`message.any` double-delivery race is unguarded.
- ✅ `social-wiring` — Grupo OLX portal leads (pattern 4),
  `app/modules/portal_leads/routers/olx_webhook.py` — uses
  `webhook_endpoint(scheme="basic_shared_secret", bypass_when_unset=False)`,
  per-request secret resolver, `@limiter.limit`, status-code-pinned tests.
  All 5 pins. Note pattern 4 has **no body binding** by construction — see
  the shape above; that is a property of the vendor's scheme, not a gap in
  this receiver. *(Added 2026-08-18: the OLX slice merged without appending
  itself here, and this list's own banner is about exactly that.)*
- ✅ `social-wiring` — ImovelWeb / OpenNavent (pattern 4),
  `app/modules/portal_leads/routers/imovelweb_webhook.py` — same, plus
  `basic_username="noctusai-imovelweb"` overriding the OLX default. All 5
  pins. Its auth-boundary test asserts strict `== 401` and enumerates the
  ONE intentionally public route.
- ✅ `whatsapp-google-scheduling` (sibling repo) — WAHA (pattern 2b)
  via vendored copy until published-package shape lands.

When a new product comes online, the inherited seed skeleton already
satisfies all 5 pins — replace `_resolve_example_secret` + the endpoint
body, keep the rest. Append to this list **only after checking the receiver
against the pins**, and mark violations 🔴 rather than omitting them —
divergence you can see is divergence someone can fix.
