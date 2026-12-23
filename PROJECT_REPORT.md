# UPI Shield: Final Project Report (Sandbox Prototype)

## Project abstract
UPI Shield is a full-stack educational payment-verification prototype combining a merchant storefront, a server-authoritative order and payment engine, a simulated UPI provider, and a fraud-awareness academy. Flask and SQLAlchemy expose REST APIs; MariaDB is the intended persistent store. The sandbox verification engine compares merchant, order, payment request, amount, and provider transaction evidence before recording payment status. The academy teaches fraud patterns through scenario guides and a database-backed quiz. This project **does not execute real UPI payments**.

## Problem statement
A merchant may be deceived by fabricated payment screenshots, manipulated transaction references, or misleading customer claims. Customers also encounter fraudulent QR codes, collect requests, refund impersonation, phishing links, and fake support. Client-controlled success indicators are insufficient evidence of settlement. An integrated demonstration is needed to illustrate safer verification and teach users to recognize payment fraud.

## Objectives
1. Make server-side pricing and discount validation authoritative.
2. Validate payment request ownership, merchant identity, amount, and provider event evidence.
3. Prevent duplicate transaction references and authenticate sandbox callbacks.
4. Present clear `PENDING`, `VERIFIED`, `FAILED`, `SUSPICIOUS`, and `REJECTED` results.
5. Educate customers and merchants using realistic, actionable safety scenarios.
6. Measure quiz knowledge with backend-scored attempts stored in the database.
7. Document and test normal, invalid, and adversarial paths honestly.

## Existing and proposed systems

**Common unsafe workflow:** A merchant accepts a screenshot or customer-supplied transaction ID as proof, or a customer follows an unverified QR/link/collect request. The displayed success state may not correspond to authoritative payment evidence.

**Proposed UPI Shield workflow:** The merchant storefront creates a server-priced order, the payment service creates an idempotent request, the sandbox emits a signed provider event, and the verification engine checks the event before marking the order paid. The academy offers seven safety guides and a 12-question quiz. This is a simulated demonstration, not an integration with NPCI or a live PSP.

## Technology stack
- Python 3, Flask, Flask-SQLAlchemy, SQLAlchemy, PyMySQL
- MariaDB `upi_shield_db` target; SQLite used in automated tests
- HTML5, CSS3, vanilla JavaScript, Bootstrap 5 CDN
- Pytest for API, database, security, and quiz integration testing
- HMAC-SHA256 signed sandbox webhook events

## Architecture and data flow
See [DIAGRAMS.md](DIAGRAMS.md) for the architecture, use cases, DFD Level 0 and Level 1, and [../ER_DIAGRAM.md](../ER_DIAGRAM.md) for the database ER diagram.

### Core modules
1. `upi_shield/routes.py`: authenticated merchant and payment REST endpoints.
2. `upi_shield/services.py`: order pricing, coupon rules, payment creation, provider verification, webhook processing.
3. `upi_shield/models.py`: 13 relational tables including the 12 requested domain tables.
4. `upi_shield/storefront.py`: same-origin demo storefront adapter with CSRF and session-bound order access.
5. `upi_shield/awareness.py`: educational endpoints and quiz progression.
6. `upi_shield/awareness_content.py`: seven original guides and 12 canonical quiz questions.

## Key security controls
- Client-provided payment success and amounts are not trusted.
- The payment engine only verifies success after signed sandbox confirmation.
- Transaction IDs and webhook event IDs have unique database constraints.
- Webhook signatures use constant-time comparison.
- Storefront and quiz POST endpoints require session CSRF tokens.
- The quiz does not expose correct answers before submission.
- No UPI PIN, OTP, or banking credentials are collected or stored.

## Functional acceptance evidence
The updated full test suite was executed with `python -m pytest -q`: **31 passed, 0 failed, 1 third-party deprecation warning**. Detailed test IDs and outcomes appear in [TEST_CASES.md](TEST_CASES.md). The payment bridge supports seven privileged sandbox scenarios and fail-closed mode selection. JavaScript syntax was checked using `node --check` for the awareness script. Tests used SQLite in memory. MariaDB connectivity and browser-based E2E automation were not executed.

## Limitations and outstanding engineering risks
**High:** Merchant authentication uses a shared API key rather than tenant-scoped identity. Concurrent distinct-key payment requests for one order are not fully serialized. Quiz session state is signed-cookie based and has no durable attempt grouping; concurrent submissions across sessions are not fully guarded.

**Medium:** Quiz identities are anonymous synthetic users, not authenticated customers. Production audit trails, durable user sessions, rate limiting, webhook timestamps/key rotation, schema migrations, and strict payment reconciliation need additional work. Browser E2E and MariaDB-specific integration tests are outstanding. Contact and shipping details from the storefront are not persisted.

**Low:** Awareness content should undergo periodic review for current provider-specific policies; accessibility and responsive behavior require manual/browser audits.

## Conclusion
UPI Shield demonstrates a complete **sandbox** checkout and awareness workflow with database-backed quiz scoring and executed automated tests. It is appropriate for an educational prototype and controlled demonstration. It must not be presented as a production banking system or as proof of real UPI settlement.
