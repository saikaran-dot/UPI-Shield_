# UPI Shield Payment Bridge and Sandbox

## Scope and trust boundaries

This is a **custom, simulated UPI sandbox**. It does not contact NPCI, banks, UPI apps, or a real payment provider. No money is moved. A success result means only that the signed sandbox provider event matched the backend's order and payment request.

- The Flask backend creates orders and payment requests using SQLAlchemy.
- `payment_requests.id` is a unique database-generated payment request identifier. `idempotency_key` is also unique.
- `upi_shield/payment_bridge.py` orchestrates sandbox scenarios and produces random `sb_evt_*` and `sb_tx_*` identifiers using `secrets.token_hex`.
- The simulated provider signs its JSON event with HMAC-SHA256 using `SANDBOX_SECRET`.
- `process_webhook()` verifies the signature, rejects conflicting transaction IDs, and persists a `payment_transactions` row, `webhook_events` row, and `verification_results` row in one database transaction.
- `verify()` compares merchant, order, amount, payment request, transaction outcome, expiration, and order state. Only `VERIFIED` changes the order to `PAID`.
- The frontend obtains the final status from backend verification records, never from a client-supplied transaction ID or screenshot.

## Configuration

```dotenv
PAYMENT_MODE=sandbox
SANDBOX_SECRET=REPLACE_WITH_LONG_RANDOM_HMAC_SECRET
SANDBOX_ADMIN_KEY=REPLACE_WITH_SEPARATE_LONG_RANDOM_KEY
MERCHANT_API_KEY=REPLACE_WITH_SEPARATE_LONG_RANDOM_KEY
DATABASE_URL=mysql+pymysql://upi_app:PASSWORD@127.0.0.1:3306/upi_shield_db
```

`PAYMENT_MODE` accepts only `sandbox` or `provider_test`. Unknown modes and `live` are rejected at startup. `provider_test` requires an explicitly injected `AUTHORIZED_PROVIDER_TEST_ADAPTER`; no provider-specific implementation or real provider webhook is included. It must be developed and tested using the provider's official test credentials and documentation. The sandbox webhook and simulator reject requests outside sandbox mode. The storefront demo simulator cannot be enabled in provider test mode. **Do not use real payment credentials.**

## Bridge API

The routes below extend the existing `/api/v1` REST API.

### `POST /api/v1/bridge/payments/{id}/simulate`

Requires `X-API-Key: <SANDBOX_ADMIN_KEY>` and JSON:

```json
{"scenario":"AMOUNT_MISMATCH"}
```

Successful simulation returns the scenario, event ID, payment request ID, order ID, final status, reason, and transaction ID when verified. A duplicate transaction returns HTTP 409 and does not create a second transaction record. The endpoint is for **privileged isolated test environments only**.

### `GET /api/v1/bridge/payments/{id}/status`

Requires `X-API-Key: <MERCHANT_API_KEY>`; returns the latest persisted verification status or PENDING when no event exists. The original `GET /api/v1/payments/{id}/verification` remains available.

### `POST /api/v1/webhooks/sandbox`

Receives raw JSON with `event_id`, `transaction_id`, `payment_request_id`, `merchant_id`, `amount_paise`, and `outcome` (`SUCCESS` or `FAILED`). The `X-Webhook-Signature` header must be the lowercase hex HMAC-SHA256 digest of the **exact raw body**. Unknown signatures return HTTP 401. Repeated event IDs return `{"duplicate":true}`. Conflicting reused transaction IDs return HTTP 409.

### `POST /api/v1/payments`

Existing endpoint, authenticated with merchant key and `Idempotency-Key` header. Creates the unique payment request ID and server-authoritative amount. It does not accept frontend success claims.

## Scenario matrix

| Scenario | Provider event | Expected final status | Order state |
|---|---|---|---|
| `SUCCESS` | Signed matching success | `VERIFIED` | `PAID` |
| `FAILED` | Signed matching failure | `FAILED` | `CREATED` |
| `PENDING` | No event emitted | `PENDING` | `CREATED` |
| `AMOUNT_MISMATCH` | Signed success, amount +1 paise | `SUSPICIOUS` | `CREATED` |
| `MERCHANT_MISMATCH` | Signed success with another existing merchant | `SUSPICIOUS` | `CREATED` |
| `DUPLICATE_TRANSACTION` | Reuses an existing transaction ID for another request | HTTP 409, no duplicate accepted | `CREATED` |
| `EXPIRED_REQUEST` | Expires the request then signs success | `SUSPICIOUS` | `CREATED` |

`MERCHANT_MISMATCH` requires a second merchant record; `DUPLICATE_TRANSACTION` requires a previously stored transaction belonging to a different payment request. Both return 409 when the prerequisite is absent. The expiration mutation is a **sandbox-only test injection** and must not be used in a real provider adapter.

## Payment state management

- A request starts as `PENDING`.
- A matching signed success can become `VERIFIED`; the order becomes `PAID`.
- A signed failure becomes `FAILED`.
- Suspicious events are appended to verification history, without marking the order paid. The request may remain `PENDING` while awaiting reconciliation.
- A verified request cannot be simulated again. A different transaction ID cannot replace a verified transaction.
- Webhook event IDs and transaction IDs have unique database constraints, and the webhook handler uses a row lock (`SELECT ... FOR UPDATE`) on the payment request in MariaDB.

## Testing evidence

`python -m pytest -q` executed **31 tests passed, 0 failed** using the Flask test client and in-memory SQLite. The seven scenario cases are in `tests/test_payment_bridge.py`; duplicate, authorization, and mode-separation cases are also included. Existing payment, storefront, quiz, and database tests were rerun.

**Not verified:** Live MariaDB connection, MariaDB-specific concurrent transactions, external provider test mode, browser automation, and real payment settlement. SQL parsing and SQLite tests are not a substitute for a MariaDB deployment test.

## Production blockers

1. Shared merchant API key is not tenant-scoped authorization.
2. Distinct-key concurrent payment creation needs stronger order-level locking and database constraints.
3. Real provider adapters require official signature verification, timestamp tolerance, key rotation, retries, and reconciliation.
4. Privileged simulator routes must not be exposed publicly.
5. Add structured audit logging, rate limiting, database migrations, and deployment-level HTTPS.
