# User Manual and Installation Guide

## Awareness academy

1. Start the Flask app and visit `http://127.0.0.1:5000/awareness`.
2. Browse seven fraud guides. Select a guide card to read the scenario, warning signs, and practical steps.
3. Open **Safety guide** for the everyday verification checklist.
4. Choose **Take the 12-question quiz**, then **Start the quiz**.
5. Read one question and select A, B, C, or D. The backend returns immediate correct/incorrect feedback and an explanation.
6. Select **Next question**. After question 12, review the final score out of 12.
7. Choose **Try again** to start a new attempt. Attempts are stored in `quiz_attempts` with a synthetic user ID. No banking data is requested.

## Merchant shopping demonstration

1. Open `http://127.0.0.1:5000/`.
2. Browse/search products, view details, and add products to your cart.
3. Update quantities, remove products, or proceed to checkout.
4. Optionally enter a valid merchant coupon.
5. Submit the order; the backend calculates the payable amount.
6. Create a payment request. In an isolated development sandbox only, the simulator can emit a signed success or failure event.
7. Read the verification result and order status. Pending or suspicious results do not mean paid.

## Installation

Requirements: Python 3.10+, MariaDB 10.5+ recommended, `pip`, and a web browser. The Bootstrap stylesheet is fetched from a public CDN; the custom CSS is local.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `.env` with `DATABASE_URL=mysql+pymysql://upi_app:PASSWORD@127.0.0.1:3306/upi_shield_db`, `FLASK_SECRET_KEY`, `MERCHANT_API_KEY`, `SANDBOX_ADMIN_KEY`, `SANDBOX_SECRET`, and `STOREFRONT_MERCHANT_ID`. Use unique high-entropy secrets. Do not commit `.env`.

For a **fresh** MariaDB instance:

```bash
mariadb -u root -p < schema.sql
mariadb -u root -p upi_shield_db < seed.sql
python run.py
```

`seed.sql` now contains the canonical 12-question awareness bank. If an existing database has no questions, run `python seed_awareness.py` after configuring `.env`; it inserts missing canonical IDs but deliberately refuses conflicting IDs. **Do not run** `awareness_questions.sql` or `seed_awareness.py` after loading the same question records with `seed.sql` unless using the idempotent Python script as intended.

For the storefront, `STOREFRONT_MERCHANT_ID=1` matches the seeded fictional merchant. `STOREFRONT_DEMO_MODE=true` enables sandbox simulation controls; only use it in an isolated development environment.

## Testing

```bash
python -m pytest -q
node --check upi_shield/static/awareness.js
node --check upi_shield/static/storefront.js
```

The automated test database is SQLite in memory, not MariaDB. Do not claim live MariaDB integration or browser end-to-end verification from these tests.

## Troubleshooting

- **Quiz bank not initialized (503):** Load the 12 questions using `seed.sql` on a fresh database or `seed_awareness.py` on an existing one.
- **CSRF error (403):** Reload `/awareness` and retry in the same browser session.
- **Storefront unavailable:** Confirm `STOREFRONT_MERCHANT_ID` refers to an existing merchant.
- **Database connection failed:** Verify MariaDB is running, credentials and database name are correct, and the app account has appropriate privileges.
- **Payment pending:** Wait for a valid sandbox/provider event; do not treat a screenshot as confirmation.
- **Quiz answers not saved:** Check database connectivity and server logs. No success is shown until the server acknowledges the answer.
