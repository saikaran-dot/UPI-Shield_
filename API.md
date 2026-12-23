# API Documentation

All JSON responses use HTTP status codes. Errors are shaped as `{"error":{"message":"..."}}`. Payment amounts are integer paise; a client-supplied amount is not accepted as authoritative.

## Existing merchant/payment REST API (`/api/v1`)

| Method | Endpoint | Purpose | Authentication |
|---|---|---|---|
| POST | `/merchants` | Create merchant | `X-API-Key` merchant key |
| GET | `/merchants/{id}` | Read merchant | Merchant key |
| POST | `/products` | Create product | Merchant key |
| GET | `/merchants/{id}/products` | List products | Merchant key |
| POST | `/coupons` | Create coupon | Merchant key |
| POST | `/orders` | Create server-priced order | Merchant key |
| GET | `/orders/{id}` | Read order | Merchant key |
| POST | `/payments` | Create payment request | Merchant key and `Idempotency-Key` |
| GET | `/payments/{id}` | Read payment request | Merchant key |
| GET | `/payments/{id}/verification` | Read latest verification | Merchant key |
| POST | `/webhooks/sandbox` | Receive signed provider event | `X-Webhook-Signature` HMAC-SHA256 |
| POST | `/sandbox/payments/{id}/simulate` | Simulate outcome | Sandbox admin key |

## Storefront adapter (`/store-api`)

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/catalog` | Configured merchant and active products |
| POST | `/quote` | Server-calculated coupon quote |
| POST | `/orders` | Create order; binds ID to browser session |
| GET | `/orders/{id}` | Session-owned order status |
| POST | `/orders/{id}/payments` | Idempotent payment request |
| GET | `/payments/{id}` | Verification status and reason |
| POST | `/payments/{id}/simulate` | Demo-only simulated event |

POST routes require `X-CSRF-Token` from the storefront page. The simulator is disabled unless `STOREFRONT_DEMO_MODE=true`.

## Awareness API (`/awareness-api`)

| Method | Endpoint | Request | Response |
|---|---|---|---|
| GET | `/topics` | None | `{"topics":[...]}` |
| POST | `/quiz/start` | `{}` | `{"total":12,"index":0,"question":{"id":1,"question":"...","options":{"A":"...",...}}}` |
| GET | `/quiz/current` | None | Current question, index, total; or complete/score/total |
| POST | `/quiz/answer` | `{"question_id":1,"selected_option":"B"}` | `{"correct":true,"correct_option":"B","explanation":"...","score":1,"complete":false,"total":12}` |

The awareness API uses a signed browser session. POST endpoints require `X-CSRF-Token` embedded in `/awareness`. The server returns no answer key before a question is answered. The answer endpoint persists one `quiz_attempts` row per accepted answer. A wrong question ID returns HTTP 409; malformed choices return HTTP 400; missing CSRF returns HTTP 403. An uninitialized quiz bank returns HTTP 503.

### Example quiz flow

1. `GET /awareness` to establish a session and CSRF token.
2. `POST /awareness-api/quiz/start` with `X-CSRF-Token`.
3. Display the returned question; choose A/B/C/D.
4. `POST /awareness-api/quiz/answer` with `question_id` and `selected_option`.
5. Display feedback and explanation, then `GET /awareness-api/quiz/current`.
6. Repeat until `complete=true`; show the server score.

The project does not include live payment-provider credentials or integrations. See [../README.md](../README.md) for detailed checkout request examples.

## Payment bridge API

| Method | Endpoint | Purpose | Authentication |
|---|---|---|---|
| POST | `/api/v1/bridge/payments/{id}/simulate` | Privileged sandbox scenario execution | Sandbox admin API key |
| GET | `/api/v1/bridge/payments/{id}/status` | Read latest verified payment status | Merchant API key |

See [PAYMENT_BRIDGE.md](PAYMENT_BRIDGE.md) for all seven scenarios, webhook signing, mode isolation, and expected outcomes.
