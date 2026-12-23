# UPI Shield MariaDB database

## Files

- `schema.sql`: MariaDB DDL generated from the application's SQLAlchemy metadata.
- `seed.sql`: Fictional test data. Execute **once** against a new, empty schema.
- `ER_DIAGRAM.md`: Mermaid ER diagram.
- `generate_schema.py`: Regenerates the DDL from `upi_shield/models.py`.
- `tests/test_database_seed.py`: Checks model creation, seed inserts, and computed money values on SQLite.

## Initialize MariaDB

MariaDB 10.5+ recommended, with InnoDB and utf8mb4 enabled. Create a dedicated database account using your organization's secret management. Do not reuse the fictional credentials in `.env.example`.

```bash
mariadb -u root -p < schema.sql
mariadb -u root -p upi_shield_db < seed.sql
```

For a least-privileged local application account, provision the account separately as an administrator and grant `SELECT, INSERT, UPDATE, DELETE` on `upi_shield_db.*`. Do not give the runtime account `DROP`, `ALTER`, or `CREATE` privileges. The schema initializer requires a separate migration/admin account.

Set `.env`:

```dotenv
DATABASE_URL=mysql+pymysql://upi_app:YOUR_PASSWORD@127.0.0.1:3306/upi_shield_db
STOREFRONT_MERCHANT_ID=1
```

Configure the other application secrets in `.env.example`, then run `python run.py`. `init_db.py` also creates tables using SQLAlchemy, but **do not combine** the SQL initialization and `init_db.py` on an existing database. There is no migration/upgrade mechanism for old singular-table deployments; start a fresh database or plan a data migration.

## Financial values

The original backend calculates in integer paise and continues to use `price_paise`, `amount_paise`, `discount_paise`, and `unit_price_paise`. The database exposes matching `DECIMAL(12,2)` **generated, stored** rupee columns (`price`, `amount`, `discount`, `unit_price`). Example: `89820` paise produces `898.20` rupees. Never insert directly into generated columns. This avoids a second independently writable money source and retains compatibility with the existing Flask services. Existing APIs still return paise.

## Tables and relationships

- `users`: customers and merchant owners; email unique; password hash optional for future authentication, never plaintext.
- `merchants`: merchant UPI IDs unique, optional owner user.
- `products`: merchant products, positive paise price, generated decimal price.
- `orders`: merchant, optional customer, server-authoritative total and discount, order status.
- `order_items`: order/product, quantity and price snapshot; one product per order.
- `payment_requests`: order, merchant, unique idempotency key and nullable unique transaction reference, expiration and status.
- `payment_transactions`: authoritative sandbox event transactions, unique transaction reference, request and merchant foreign keys.
- `verification_results`: historical status/reason entries, no uniqueness constraint on payment request ID.
- `coupons`: merchant-scoped unique coupon code, percentage and optional expiration.
- `audit_logs`: actor, merchant, entity, JSON details, timestamp.
- `quiz_questions`: multiple-choice fraud-awareness questions and explanations.
- `quiz_attempts`: customer answers and correctness.
- `webhook_events`: unique event ID to prevent duplicate webhook processing.

All financial records use InnoDB foreign keys and CHECK constraints for relevant positive amounts. Created/updated timestamps are present on mutable core entities; history/event tables are append-only by application convention and contain creation timestamps. `updated_at` uses `ON UPDATE CURRENT_TIMESTAMP` in the generated SQL.

## Status conventions

- Orders: `CREATED`, `PAID` (existing backend states).
- Payment requests: `PENDING`, `VERIFIED`, `FAILED`, `REJECTED`.
- Verification history: `PENDING`, `VERIFIED`, `SUSPICIOUS`, `REJECTED`, `FAILED`.
- Transactions: `SUCCESS`, `FAILED`.

Status fields are strings to preserve compatibility with existing services. State-transition enforcement is primarily in the verification engine; database-level enums/triggers and stronger reconciliation rules are not yet implemented.

## Seed dataset

| Entity | Quantity | Example |
|---|---:|---|
| Users | 3 | Fictional owners and buyer |
| Merchants | 2 | Bengaluru Tech Essentials; Green Leaf Lifestyle |
| Products | 6 | Wireless Headphones, USB-C Charging Cable |
| Coupons | 2 | SHIELD10; GREEN15 |
| Orders | 3 | Paid, created/pending, failed-payment |
| Payment requests | 3 | VERIFIED, PENDING, FAILED |
| Payment transactions | 2 | Sandbox success and failure |
| Verification history | 5 | PENDING, VERIFIED, SUSPICIOUS, FAILED |
| Quiz questions | 2 | UPI PIN and screenshot safety |
| Quiz attempts | 2 | Fictional learner responses |
| Audit logs | 2 | Sandbox seed events |
| Webhook events | 2 | Seed event IDs |

Seed UPI IDs end in `@shieldtest` and are **not real payment addresses**. Email addresses use `.invalid`. No banking credentials, UPI PINs, or OTPs are present.

## Validation and limitations

- `schema.sql` and `seed.sql` parsed using the `sqlglot` MySQL dialect (32 and 16 statements, respectively).
- All 10 application tests passed using SQLite, including a test that loads the seed data and verifies decimal conversions.
- **MariaDB server/client were not available in the execution environment.** MariaDB DDL execution, foreign-key behavior, connection, concurrent transactions, and isolation semantics remain unverified.
- Concurrent payment requests with distinct idempotency keys for the same order are not fully serialized. Add order-level locking and database constraints before any real payment integration.
- The audit log and verification history are not protected against privileged updates/deletes; implement append-only database permissions or archival controls for stronger audit guarantees.
- Use a schema migration tool such as Alembic for subsequent schema changes.

## Connection verification commands (on a configured host)

```bash
mariadb -u upi_app -p upi_shield_db -e "SELECT COUNT(*) AS merchants FROM merchants;"
mariadb -u upi_app -p upi_shield_db -e "SELECT id,amount_paise,amount FROM orders ORDER BY id;"
python -m pytest -q
```

Do not treat these commands as executed MariaDB tests; they are deployment verification instructions.
