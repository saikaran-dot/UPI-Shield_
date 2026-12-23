import pytest
from upi_shield import create_app,db
from upi_shield.models import Merchant,Product,Coupon,Order

@pytest.fixture
def shop_client():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','SECRET_KEY':'test-session-key','MERCHANT_API_KEY':'merchant-test','SANDBOX_ADMIN_KEY':'admin-test','SANDBOX_SECRET':'signing-test','STOREFRONT_MERCHANT_ID':1,'STOREFRONT_DEMO_MODE':True})
    with app.app_context():
        db.create_all()
        db.session.add(Merchant(name='Shield Store',upi_id='store@upi'))
        db.session.flush()
        db.session.add_all([Product(merchant_id=1,name='Notebook',price_paise=25000),Product(merchant_id=1,name='Headphones',price_paise=50000),Coupon(merchant_id=1,code='SAVE20',percent_off=20)])
        db.session.commit()
        yield app.test_client()
        db.session.remove();db.drop_all()

def start(client):
    page=client.get('/')
    assert page.status_code==200
    assert b'UPI' in page.data
    with client.session_transaction() as sess: token=sess['csrf']
    return {'X-CSRF-Token':token}

def test_full_storefront_checkout(shop_client):
    c=shop_client;h=start(c)
    assert len(c.get('/store-api/catalog').json['products'])==2
    items=[{'product_id':1,'quantity':2}]
    quote=c.post('/store-api/quote',json={'items':items,'coupon':'SAVE20'},headers=h)
    assert quote.status_code==200 and quote.json['total_paise']==40000
    order=c.post('/store-api/orders',json={'items':items,'coupon':'SAVE20','amount_paise':1},headers=h)
    assert order.status_code==201 and order.json['amount_paise']==40000
    oid=order.json['id']
    payment=c.post(f'/store-api/orders/{oid}/payments',json={},headers={**h,'Idempotency-Key':'storefront-unique-1'})
    assert payment.status_code==201
    pid=payment.json['id']
    assert c.get(f'/store-api/payments/{pid}').json['status']=='PENDING'
    assert c.post(f'/store-api/payments/{pid}/simulate',json={'outcome':'SUCCESS'},headers=h).json['status']=='VERIFIED'
    assert c.get(f'/store-api/payments/{pid}').json['status']=='VERIFIED'
    assert c.get(f'/store-api/orders/{oid}').json['status']=='PAID'
    assert c.post(f'/store-api/orders/{oid}/payments',json={},headers={**h,'Idempotency-Key':'storefront-unique-1'}).json['id']==pid

def test_storefront_security(shop_client):
    c=shop_client;h=start(c)
    assert c.post('/store-api/orders',json={'items':[{'product_id':1,'quantity':1}]}).status_code==403
    assert c.post('/store-api/quote',json={'items':[{'product_id':1,'quantity':1}],'coupon':'BAD'},headers=h).status_code==400
    assert c.get('/store-api/orders/999').status_code==404
    assert c.get('/store-api/payments/999').status_code==404
    assert c.post('/store-api/orders',json={'items':[{'product_id':1,'quantity':0}]},headers=h).status_code==400

def test_sandbox_disabled():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','SECRET_KEY':'test-session-key','MERCHANT_API_KEY':'merchant-test','SANDBOX_ADMIN_KEY':'admin-test','SANDBOX_SECRET':'signing-test','STOREFRONT_MERCHANT_ID':1,'STOREFRONT_DEMO_MODE':False})
    with app.app_context():
        db.create_all();db.session.add(Merchant(name='Store',upi_id='test@upi'));db.session.add(Product(merchant_id=1,name='Item',price_paise=100));db.session.commit()
        c=app.test_client();h=start(c)
        order=c.post('/store-api/orders',json={'items':[{'product_id':1,'quantity':1}]},headers=h).json['id']
        payment=c.post(f'/store-api/orders/{order}/payments',json={},headers={**h,'Idempotency-Key':'unique-demo-key'}).json['id']
        assert c.post(f'/store-api/payments/{payment}/simulate',json={'outcome':'SUCCESS'},headers=h).status_code==403
        db.session.remove();db.drop_all()
