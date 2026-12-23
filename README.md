# UPI Shield backend (sandbox prototype)

Flask REST API, SQLAlchemy models, server-side pricing, payment verification, HMAC-authenticated sandbox events, and pytest tests. **No real UPI transactions are performed.** Amounts are integer paise. The sandbox admin API is a privileged test-only interface and must never be exposed to customers.

## Setup

Python 3.10+ recommended. Create a MariaDB database and a least-privileged application user, then:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Replace every placeholder in .env and set a valid MariaDB DATABASE_URL
python init_db.py
python run.py
```

Do not commit `.env`. For local automated tests, run `python -m pytest -q` (tests use isolated SQLite, **not MariaDB**). `init_db.py` creates tables for a fresh prototype database; schema migrations and production deployment are not included.

## API contract

All endpoints use `/api/v1`. All routes except the webhook require `X-API-Key: <MERCHANT_API_KEY>`. The sandbox simulation endpoint instead requires `X-API-Key: <SANDBOX_ADMIN_KEY>`. Keys are shared across merchants in this prototype, **not tenant-scoped authentication**.

| Method | Path | JSON request / behavior |
|---|---|---|
| POST | `/merchants` | `{ "name":"Demo", "upi_id":"demo@upi" }` |
| GET | `/merchants/{id}` | Merchant details |
| POST | `/products` | `{ "merchant_id":1, "name":"Book", "price_paise":10000 }` |
| GET | `/merchants/{id}/products` | Active products |
| POST | `/coupons` | `{ "merchant_id":1, "code":"SAVE10", "percent_off":10 }` |
| POST | `/orders` | `{ "merchant_id":1, "items":[{"product_id":1,"quantity":2}], "coupon":"SAVE10" }` (coupon optional) |
| GET | `/orders/{id}` | Server-calculated amount, items, state |
| POST | `/payments` | `{ "order_id":1 }` and `Idempotency-Key: unique-string-at-least-8-chars` |
| GET | `/payments/{id}` | Payment request state |
| GET | `/payments/{id}/verification` | Most recent verification result, or PENDING |
| POST | `/sandbox/payments/{id}/simulate` | `{ "outcome":"SUCCESS" }` or `FAILED`; admin-only |
| POST | `/webhooks/sandbox` | Signed JSON event (below) |

Example webhook payload:

```json
{"event_id":"evt-1","transaction_id":"sandbox_tx-1","payment_request_id":1,"merchant_id":1,"amount_paise":18000,"outcome":"SUCCESS"}
```

Send `X-Webhook-Signature` as the lowercase hex HMAC-SHA256 of the **exact raw request body** using `SANDBOX_SECRET`. Repeated `event_id` is acknowledged as duplicate. Unique transaction IDs prevent reuse across payments. `VERIFIED` marks the order `PAID`; mismatched provider fields are `SUSPICIOUS`, invalid states may be `REJECTED`, absence of provider evidence is `PENDING`, and provider failure is `FAILED`.

API errors use `{ "error": { "message": "..." } }` and appropriate 4xx/5xx HTTP status codes.

## Security and deployment limitations

- The sandbox is authoritative **only for its own simulated events**; this does not prove actual UPI settlement.
- The merchant API key is global. Before production use, implement real tenant identities and merchant-scoped authorization. Do not expose these privileged routes directly to untrusted browsers.
- HMAC authenticates event contents, and event IDs prevent exact replay, but production integrations also need provider-specific timestamps, key rotation, and reconciliation.
- MariaDB concurrency, transaction isolation, and crash recovery are not tested. A database-level unique idempotency key exists, but simultaneous distinct-key payment creation for one order needs stronger transactional locking and database constraints.
- Rate limiting, audit-grade structured JSON logs, database migrations, secret rotation, provider integrations, and browser end-to-end tests remain future work.
- Run behind HTTPS and a reverse proxy. Never collect UPI PINs, OTPs, or banking credentials.

## Merchant storefront

The same Flask app now serves the responsive website at `/` (hash-based views: `#home`, `#products`, `#product/{id}`, `#cart`, `#checkout`, `#payment`, `#verification`, `#orders`). Its HTML/CSS/JavaScript live under `upi_shield/templates/storefront.html` and `upi_shield/static/`. Bootstrap 5 is loaded from a CDN; the custom responsive CSS also provides layout styles.

1. Create a merchant, products, and optionally coupons using the existing authenticated `/api/v1` endpoints (see API contract above).
2. Set `STOREFRONT_MERCHANT_ID` to that merchant's database ID.
3. Set a strong `FLASK_SECRET_KEY` to protect browser sessions.
4. For an **isolated development environment only**, set `STOREFRONT_DEMO_MODE=true` to show the sandbox success/failure simulation controls. **Never enable this on a publicly reachable server.**
5. Start `python run.py`, then visit `http://127.0.0.1:5000/`.

The browser calls same-origin `/store-api/*` routes. No privileged API keys are sent to the browser. POST operations require a session CSRF token. A session-bound list restricts access to the orders created by that browser session. Cart contents and the most recent order/payment IDs are held in browser `sessionStorage` for this demo. Checkout name/email fields are validated by the browser but deliberately not persisted, because the backend has no customer/contact model; do not treat them as fulfilled shipping/contact functionality.

**Storefront API endpoints:** `GET /store-api/catalog`, `POST /store-api/quote`, `POST /store-api/orders`, `GET /store-api/orders/{id}`, `POST /store-api/orders/{id}/payments`, `GET /store-api/payments/{id}`, `POST /store-api/payments/{id}/simulate` (demo-only). These are a same-origin storefront adapter to existing backend services, not new payment-provider endpoints. Server-side order creation and verification use the existing services.

**Testing:** `python -m pytest -q` includes storefront integration tests for catalog, coupon quote, order creation, idempotent payment, sandbox confirmation, CSRF, invalid input, and disabled simulation. Browser automation and real MariaDB integration have not been executed. This is a sandbox demo, not a production storefront. Before deployment, add customer accounts, tenant-scoped authorization, shipping/contact handling, durable carts, CSP, rate limiting, and production-grade payment orchestration.

## Fraud awareness and QA module

Visit `/awareness` for seven scenario-based fraud guides, a practical safety checklist, and a 12-question one-at-a-time quiz. The Flask `/awareness-api` endpoints score answers on the server and persist each accepted answer in `quiz_attempts` associated with a synthetic anonymous `users` record. No UPI PIN, OTP, or banking credential is collected.

The current `seed.sql` includes all 12 questions for fresh databases. For an existing database, run `python seed_awareness.py` after setting `.env`. The script refuses conflicting canonical IDs. Do not load the alternate `awareness_questions.sql` on top of already seeded question rows.

Project documentation is in `docs/`: `PROJECT_REPORT.md`, `DIAGRAMS.md`, `API.md`, `TEST_CASES.md`, and `USER_MANUAL.md`. See `ER_DIAGRAM.md` and `DATABASE.md` for the relational schema. Tests run with `python -m pytest -q`.

## Payment bridge and sandbox scenarios

`PAYMENT_MODE=sandbox` enables the isolated simulated provider. `POST /api/v1/bridge/payments/{id}/simulate` (sandbox admin key) accepts `SUCCESS`, `FAILED`, `PENDING`, `AMOUNT_MISMATCH`, `MERCHANT_MISMATCH`, `DUPLICATE_TRANSACTION`, or `EXPIRED_REQUEST`. `GET /api/v1/bridge/payments/{id}/status` (merchant key) returns the latest backend verification result. See `docs/PAYMENT_BRIDGE.md` for the complete scenario matrix, prerequisites, signed webhook contract, and test evidence. Provider test mode is only an adapter interface, not a functioning third-party integration.
