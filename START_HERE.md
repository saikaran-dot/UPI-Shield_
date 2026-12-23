# UPI Shield: One Integrated Website

This is **one Flask application**, not five disconnected projects. The application registers the storefront, fraud academy, payment bridge, REST API, and SQLAlchemy database models together.

## Quick launch: fully usable local sandbox

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python demo.py
```

Visit:
- **http://127.0.0.1:5000/**: merchant website with products, cart, coupon, checkout, sandbox payment, verification, and order tracking.
- **http://127.0.0.1:5000/awareness**: fraud-awareness library, safety guide, and interactive 12-question quiz.

Both websites link to each other through their navigation. The demo automatically initializes a **local SQLite file** with six products, the `SHIELD10` coupon, and 12 quiz questions. All payment events are simulated and signed; no real money moves. Quiz answers and orders persist in the demo SQLite file between restarts. To reset the demo, stop the server and delete `upi_shield_demo.sqlite3`.

**Important:** `demo.py` uses fixed *local-only demonstration secrets*, binds to `127.0.0.1`, and must **never** be deployed on a network or exposed to the internet. The sandbox payment simulation controls are only for local demonstration.

## MariaDB-backed deployment (separate from the quick demo)

1. Install MariaDB 10.5+ and create an application account.
2. Initialize the fresh database using `mariadb -u root -p < schema.sql`, then `mariadb -u root -p upi_shield_db < seed.sql`.
3. `cp .env.example .env` and replace **all** secrets and database credentials.
4. Set `STOREFRONT_MERCHANT_ID=1`, `PAYMENT_MODE=sandbox`, and `STOREFRONT_DEMO_MODE=false`.
5. Run `python run.py` and open the same URLs.

For a strictly isolated MariaDB demo, you may enable `STOREFRONT_DEMO_MODE=true`; **never expose this mode publicly**. With demo mode disabled, payment confirmation must come from an authenticated sandbox webhook, not a customer-facing simulation button.

## Navigation map

| Section | Route |
|---|---|
| Merchant home | `/` or `/#home` |
| Products | `/#products` |
| Product details | `/#product/1` |
| Cart | `/#cart` |
| Checkout and coupon | `/#checkout` |
| Payment request | `/#payment` |
| Verification result | `/#verification` |
| Order tracking | `/#orders` |
| Fraud academy | `/awareness` |
| Fraud guide | `/awareness#topic-qr` (other slugs in `awareness_content.py`) |
| Safety guide | `/awareness#guide` |
| Quiz | `/awareness#quiz` |

## Verification and limitations

`python -m pytest -q` exercises the Flask APIs, storefront, sandbox scenarios, database models, and quiz. A live MariaDB server, browser automation, and real payment-provider integration are not part of this quick demo. See `docs/PAYMENT_BRIDGE.md` and `docs/TEST_CASES.md` for the detailed engineering status.
