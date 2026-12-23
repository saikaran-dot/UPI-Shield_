"""Launch the fully integrated website with a local, isolated SQLite sandbox.

Run `python demo.py`; creates a persistent local demonstration database.
Not a MariaDB or production deployment.
"""
from pathlib import Path
from upi_shield import create_app, db
from upi_shield.models import Merchant, Product, Coupon, QuizQuestion
from upi_shield.awareness_content import QUESTIONS

DB_PATH = Path(__file__).resolve().parent / 'upi_shield_demo.sqlite3'
app = create_app({
    'SQLALCHEMY_DATABASE_URI': f'sqlite:///{DB_PATH}',
    'SECRET_KEY': 'local-demo-only-change-before-any-network-exposure',
    'MERCHANT_API_KEY': 'local-merchant-demo-only',
    'SANDBOX_ADMIN_KEY': 'local-admin-demo-only',
    'SANDBOX_SECRET': 'local-hmac-demo-only',
    'STOREFRONT_MERCHANT_ID': 1,
    'STOREFRONT_DEMO_MODE': True,
    'PAYMENT_MODE': 'sandbox',
})

with app.app_context():
    db.create_all()
    if not db.session.get(Merchant,1):
        db.session.add(Merchant(id=1,name='UPI Shield Demo Store',upi_id='shielddemo@invalid'))
        db.session.flush()
    products = [
        (1,'Wireless Headphones',249900),(2,'USB-C Charging Cable',49900),
        (3,'Smart Desk Lamp',179900),(4,'Laptop Sleeve',89900),
        (5,'Reusable Water Bottle',69900),(6,'Organic Cotton Tote',39900),
    ]
    for pid,name,price in products:
        if not db.session.get(Product,pid):
            db.session.add(Product(id=pid,merchant_id=1,name=name,price_paise=price,active=True))
    if not db.session.get(Coupon,1):
        db.session.add(Coupon(id=1,merchant_id=1,code='SHIELD10',percent_off=10))
    for i,(question,a,b,c,d,correct,explanation) in enumerate(QUESTIONS,1):
        if not db.session.get(QuizQuestion,i):
            db.session.add(QuizQuestion(id=i,question=question,option_a=a,option_b=b,option_c=c,option_d=d,correct_option=correct,explanation=explanation,active=True))
    db.session.commit()

if __name__ == '__main__':
    print('UPI Shield integrated sandbox: http://127.0.0.1:5000/')
    print('Fraud academy: http://127.0.0.1:5000/awareness')
    print('Coupon: SHIELD10. No real payments. Bind only to localhost.')
    app.run(host='127.0.0.1',port=5000,debug=False)
