# Executed Test Case Documentation

**Environment:** Python 3.12, Flask test client, in-memory SQLite, Pytest. **Actual execution:** `python -m pytest -q` after implementing awareness and verification tests. **Result:** 22 passed, 0 failed, 1 third-party Pytest deprecation warning. These are application/unit/integration tests, not live MariaDB or browser E2E tests.

| Test ID | Input / scenario | Expected result | Actual result | Status |
|---|---|---|---|---|
| QA-01 | Create merchant, product, order, simulate success | Verified payment; order PAID; idempotent retry | Assertions satisfied | PASS |
| QA-02 | Coupon SAVE10, 3 items; tampered frontend amount | Backend total 27000 paise; invalid coupon/qty rejected | Assertions satisfied | PASS |
| QA-03 | Missing API key, Boolean price, empty items | HTTP 401/400 | Assertions satisfied | PASS |
| QA-04 | Forged webhook signature; replayed event | HTTP 401; duplicate event recognized | Assertions satisfied | PASS |
| QA-05 | Signed transaction with wrong amount | SUSPICIOUS; order not paid | Assertions satisfied | PASS |
| QA-06 | Sandbox provider failure | FAILED; order unpaid | Assertions satisfied | PASS |
| QA-07 | Storefront product/quote/order/payment flow | Coupon applied, backend amount, VERIFIED and PAID | Assertions satisfied | PASS |
| QA-08 | Storefront missing CSRF, bad coupon, invalid order | 403/400/404 responses | Assertions satisfied | PASS |
| QA-09 | Storefront simulation disabled | HTTP 403 | Assertions satisfied | PASS |
| QA-10 | Load fictional SQL seed and generated decimal views | 2 merchants, 6 products, 5 verification rows; exact money values | Assertions satisfied | PASS |
| QA-11 | 12 questions, correct answers | 12/12 score, 12 persisted rows, no answer key before submission | Assertions satisfied | PASS |
| QA-12 | Wrong quiz answer, duplicate answer, missing CSRF, invalid choice | Score 0 for wrong; replay 409; CSRF 403; invalid 400 | Assertions satisfied | PASS |
| QA-13 | Payment merchant ID points to nonexistent merchant | Verification fails with 404, never VERIFIED | Assertions satisfied | PASS |
| QA-14 | Payment request amount changed | REJECTED | Assertions satisfied | PASS |
| QA-15 | Payment request references nonexistent order | Verification fails with 404 | Assertions satisfied | PASS |
| QA-16 | Expired payment request plus signed successful transaction object | SUSPICIOUS | Assertions satisfied | PASS |
| QA-17 | Reuse transaction reference with conflicting amount | HTTP 409 | Assertions satisfied | PASS |
| QA-18 | Valid sandbox success | VERIFIED | Assertions satisfied | PASS |
| QA-19 | Valid sandbox failure | FAILED | Assertions satisfied | PASS |
| QA-20 | Payment without provider confirmation | PENDING | Assertions satisfied | PASS |
| QA-21 | Forged webhook signature | HTTP 401 | Assertions satisfied | PASS |
| QA-22 | Signed provider amount mismatch | SUSPICIOUS and persisted latest verification result | Assertions satisfied | PASS |

## Not executed / blocked

| Test ID | Input / scenario | Expected result | Actual result | Status |
|---|---|---|---|---|
| QA-23 | Run `schema.sql` and `seed.sql` on live MariaDB | Tables, constraints, rows created | No MariaDB server/client available | BLOCKED |
| QA-24 | Concurrent distinct-key requests against MariaDB | At most one active payment per order | Not executed; existing design needs stronger locking | NOT TESTED |
| QA-25 | Browser E2E on desktop/mobile | Pages, quiz, and checkout usable | No browser binary available for automation | NOT TESTED |
| QA-26 | Real UPI provider integration | Provider-authoritative real settlement | Not implemented; sandbox only | NOT TESTED |

## Review priorities

- **Critical for production:** Shared merchant API key lacks tenant authorization.
- **High:** Payment concurrency and reconciliation need stronger controls.
- **Medium:** Quiz attempt grouping and durable session tracking; rate limiting; accessibility audit.
- **Low:** Broader UI visual regression coverage and provider-specific content review.

## Payment bridge execution extension

After implementing the payment bridge, the full suite was rerun: **31 passed, 0 failed, 1 third-party deprecation warning**. The earlier 22-test result above is retained as a historical result.

| Test ID | Input | Expected | Actual | Status |
|---|---|---|---|---|
| QA-27 | SUCCESS signed sandbox event | VERIFIED, order PAID, transaction persisted | Assertions satisfied | PASS |
| QA-28 | FAILED signed sandbox event | FAILED, order unpaid, transaction persisted | Assertions satisfied | PASS |
| QA-29 | PENDING without provider event | PENDING, no transaction persisted | Assertions satisfied | PASS |
| QA-30 | AMOUNT_MISMATCH by 1 paise | SUSPICIOUS, order unpaid | Assertions satisfied | PASS |
| QA-31 | MERCHANT_MISMATCH with second merchant | SUSPICIOUS, order unpaid | Assertions satisfied | PASS |
| QA-32 | EXPIRED_REQUEST then signed success | SUSPICIOUS, order unpaid | Assertions satisfied | PASS |
| QA-33 | DUPLICATE_TRANSACTION reference reused | HTTP 409; one transaction remains | Assertions satisfied | PASS |
| QA-34 | Unauthorized or invalid sandbox scenario; repeat after verified | 401, 400, 409 | Assertions satisfied | PASS |
| QA-35 | Unknown mode, missing provider test adapter, mixed modes | Startup fails closed | Assertions satisfied | PASS |

The seven scenario tests exercise API → payment bridge → signed webhook → verification engine → database → status API using Flask's test client and SQLite. They are API-level end-to-end tests, **not browser-based or live MariaDB end-to-end tests**.
