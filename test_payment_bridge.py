"""End-to-end Flask API tests for all seven sandbox scenarios."""
import pytest
from upi_shield import create_app,db
from upi_shield.models import Merchant,Product,Order,PaymentRequest,ProviderTransaction,VerificationResult,WebhookEvent

@pytest.fixture
def bridge_client():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','SECRET_KEY':'bridge-test','MERCHANT_API_KEY':'merchant-test','SANDBOX_ADMIN_KEY':'admin-test','SANDBOX_SECRET':'signing-test','PAYMENT_MODE':'sandbox'})
    with app.app_context():
        db.create_all()
        db.session.add_all([Merchant(name='Merchant One',upi_id='one@demo'),Merchant(name='Merchant Two',upi_id='two@demo')])
        db.session.flush()
        db.session.add(Product(merchant_id=1,name='Item',price_paise=25000))
        db.session.commit()
        yield app.test_client()
        db.session.remove();db.drop_all()

def create_payment(client,sequence):
    h={'X-API-Key':'merchant-test'}
    order=client.post('/api/v1/orders',json={'merchant_id':1,'items':[{'product_id':1,'quantity':1}]},headers=h)
    assert order.status_code==201
    oid=order.json['id']
    p=client.post('/api/v1/payments',json={'order_id':oid},headers={**h,'Idempotency-Key':f'bridge-key-{sequence}'})
    assert p.status_code==201
    return oid,p.json['id']

def simulate(client,pid,scenario):
    return client.post(f'/api/v1/bridge/payments/{pid}/simulate',json={'scenario':scenario},headers={'X-API-Key':'admin-test'})

def status(client,pid):
    return client.get(f'/api/v1/bridge/payments/{pid}/status',headers={'X-API-Key':'merchant-test'}).json

@pytest.mark.parametrize('scenario,expected,order_state',[
    ('SUCCESS','VERIFIED','PAID'),
    ('FAILED','FAILED','CREATED'),
    ('PENDING','PENDING','CREATED'),
    ('AMOUNT_MISMATCH','SUSPICIOUS','CREATED'),
    ('MERCHANT_MISMATCH','SUSPICIOUS','CREATED'),
    ('EXPIRED_REQUEST','SUSPICIOUS','CREATED'),
])
def test_sandbox_scenario(bridge_client,scenario,expected,order_state):
    c=bridge_client
    oid,pid=create_payment(c,scenario)
    result=simulate(c,pid,scenario)
    assert result.status_code==200, result.json
    assert result.json['status']==expected
    assert status(c,pid)['status']==expected
    assert c.get(f'/api/v1/orders/{oid}',headers={'X-API-Key':'merchant-test'}).json['status']==order_state
    with c.application.app_context():
        assert db.session.query(ProviderTransaction).filter_by(payment_request_id=pid).count()==(0 if scenario=='PENDING' else 1)
        assert db.session.query(VerificationResult).filter_by(payment_request_id=pid).count()==(0 if scenario=='PENDING' else 1)
        if scenario=='EXPIRED_REQUEST':
            assert db.session.get(PaymentRequest,pid).expires_at is not None

def test_duplicate_transaction_scenario(bridge_client):
    c=bridge_client
    _,first=create_payment(c,'duplicate-source')
    assert simulate(c,first,'SUCCESS').json['status']=='VERIFIED'
    _,second=create_payment(c,'duplicate-target')
    response=simulate(c,second,'DUPLICATE_TRANSACTION')
    assert response.status_code==409
    assert status(c,second)['status']=='PENDING'
    with c.application.app_context():
        assert db.session.query(ProviderTransaction).count()==1
        assert db.session.query(WebhookEvent).count()==1

def test_bridge_authorization_and_invalid_state(bridge_client):
    c=bridge_client
    _,pid=create_payment(c,'security')
    assert c.post(f'/api/v1/bridge/payments/{pid}/simulate',json={'scenario':'SUCCESS'}).status_code==401
    assert simulate(c,pid,'UNKNOWN').status_code==400
    assert simulate(c,pid,'SUCCESS').json['status']=='VERIFIED'
    assert simulate(c,pid,'SUCCESS').status_code==409

def test_payment_mode_fails_closed():
    with pytest.raises(RuntimeError,match='requires an explicitly configured'):
        create_app({'TESTING':True,'PAYMENT_MODE':'provider_test'})
    with pytest.raises(RuntimeError,match='PAYMENT_MODE must'):
        create_app({'TESTING':True,'PAYMENT_MODE':'live'})
    with pytest.raises(RuntimeError,match='cannot be enabled'):
        create_app({'TESTING':True,'PAYMENT_MODE':'provider_test','AUTHORIZED_PROVIDER_TEST_ADAPTER':object(),'STOREFRONT_DEMO_MODE':True})
