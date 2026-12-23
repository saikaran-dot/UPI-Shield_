"""Security and payment verification matrix; all results derive from real service calls."""
import json
from datetime import datetime,timedelta,timezone
from upi_shield import db
from upi_shield.models import Merchant,Order,PaymentRequest,ProviderTransaction,VerificationResult
from upi_shield.services import verify,signature

def payment(client,setup_order,key='matrix-key-1'):
    h,m,p,o=setup_order
    result=client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':key})
    assert result.status_code==201
    return result.json['id']

def test_merchant_validation(client,setup_order):
    pid=payment(client,setup_order)
    with client.application.app_context():
        p=db.session.get(PaymentRequest,pid)
        p.merchant_id=999
        db.session.flush()
        # A nonexistent merchant is a hard validation error; no success is returned.
        from upi_shield import APIError
        try: verify(p)
        except APIError as e: assert e.status==404
        else: assert False,'Expected merchant rejection'
        db.session.rollback()

def test_amount_mismatch(client,setup_order):
    pid=payment(client,setup_order)
    with client.application.app_context():
        p=db.session.get(PaymentRequest,pid)
        p.amount_paise+=100
        assert verify(p)[0]=='REJECTED'
        db.session.rollback()

def test_order_validation(client,setup_order):
    pid=payment(client,setup_order)
    with client.application.app_context():
        p=db.session.get(PaymentRequest,pid)
        p.order_id=999
        from upi_shield import APIError
        try: verify(p)
        except APIError as e: assert e.status==404
        else: assert False,'Expected order rejection'
        db.session.rollback()

def test_expired_payment_request(client,setup_order):
    pid=payment(client,setup_order)
    with client.application.app_context():
        p=db.session.get(PaymentRequest,pid)
        p.expires_at=datetime.now(timezone.utc)-timedelta(minutes=1)
        tx=ProviderTransaction(transaction_id='expired-tx',payment_request_id=pid,merchant_id=p.merchant_id,amount_paise=p.amount_paise,outcome='SUCCESS')
        assert verify(p,tx)[0]=='SUSPICIOUS'
        db.session.rollback()

def test_duplicate_transaction_reference(client,setup_order):
    h,m,prod,oid=setup_order
    pid=payment(client,setup_order)
    event={'event_id':'evt-one','transaction_id':'tx-unique','payment_request_id':pid,'merchant_id':m,'amount_paise':20000,'outcome':'SUCCESS'}
    raw=json.dumps(event).encode()
    with client.application.app_context(): sig=signature(raw)
    assert client.post('/api/v1/webhooks/sandbox',data=raw,headers={'X-Webhook-Signature':sig}).json['status']=='VERIFIED'
    event['event_id']='evt-two';event['amount_paise']=1
    raw=json.dumps(event).encode()
    with client.application.app_context(): sig=signature(raw)
    assert client.post('/api/v1/webhooks/sandbox',data=raw,headers={'X-Webhook-Signature':sig}).status_code==409

def test_successful_payment(client,setup_order):
    pid=payment(client,setup_order)
    result=client.post(f'/api/v1/sandbox/payments/{pid}/simulate',json={'outcome':'SUCCESS'},headers={'X-API-Key':'admin-test'})
    assert result.json['status']=='VERIFIED'

def test_failed_payment_matrix(client,setup_order):
    pid=payment(client,setup_order)
    result=client.post(f'/api/v1/sandbox/payments/{pid}/simulate',json={'outcome':'FAILED'},headers={'X-API-Key':'admin-test'})
    assert result.json['status']=='FAILED'

def test_pending_payment(client,setup_order):
    pid=payment(client,setup_order)
    h,*_=setup_order
    assert client.get(f'/api/v1/payments/{pid}/verification',headers=h).json['status']=='PENDING'

def test_webhook_authentication(client,setup_order):
    pid=payment(client,setup_order)
    assert client.post('/api/v1/webhooks/sandbox',data=b'{}',headers={'X-Webhook-Signature':'forged'}).status_code==401

def test_suspicious_transaction_detection(client,setup_order):
    pid=payment(client,setup_order)
    h,m,*_=setup_order
    event={'event_id':'suspicious-event','transaction_id':'suspicious-tx','payment_request_id':pid,'merchant_id':m,'amount_paise':1,'outcome':'SUCCESS'}
    raw=json.dumps(event).encode()
    with client.application.app_context(): sig=signature(raw)
    result=client.post('/api/v1/webhooks/sandbox',data=raw,headers={'X-Webhook-Signature':sig})
    assert result.json['status']=='SUSPICIOUS'
    assert client.get(f'/api/v1/payments/{pid}/verification',headers=h).json['status']=='SUSPICIOUS'
