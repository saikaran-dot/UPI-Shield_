import json
from upi_shield.services import signature

def test_checkout_success(client,setup_order):
    h,m,p,o=setup_order
    payment=client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':'checkout-123'}).json
    assert payment['amount_paise']==20000
    assert client.get(f'/api/v1/payments/{payment["id"]}/verification',headers=h).json['status']=='PENDING'
    assert client.post(f'/api/v1/sandbox/payments/{payment["id"]}/simulate',json={'outcome':'SUCCESS'},headers={'X-API-Key':'admin-test'}).json['status']=='VERIFIED'
    assert client.get(f'/api/v1/orders/{o}',headers=h).json['status']=='PAID'
    assert client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':'checkout-123'}).json['id']==payment['id']
    assert client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':'checkout-456'}).status_code==409

def test_pricing_and_coupon(client,setup_order):
    h,m,p,o=setup_order
    assert client.post('/api/v1/coupons',json={'merchant_id':m,'code':'SAVE10','percent_off':10},headers=h).status_code==201
    result=client.post('/api/v1/orders',json={'merchant_id':m,'items':[{'product_id':p,'quantity':3}],'coupon':'SAVE10','amount_paise':1},headers=h)
    assert result.json['amount_paise']==27000
    assert result.json['discount_paise']==3000
    assert client.post('/api/v1/orders',json={'merchant_id':m,'items':[{'product_id':p,'quantity':0}]},headers=h).status_code==400
    assert client.post('/api/v1/orders',json={'merchant_id':m,'items':[{'product_id':p,'quantity':1}],'coupon':'BAD'},headers=h).status_code==400

def test_auth_and_input(client,setup_order):
    h,m,p,o=setup_order
    assert client.get(f'/api/v1/orders/{o}').status_code==401
    assert client.post('/api/v1/products',json={'merchant_id':m,'name':'Bad','price_paise':True},headers=h).status_code==400
    assert client.post('/api/v1/orders',json={'merchant_id':m,'items':[]},headers=h).status_code==400

def test_webhook_signature_and_duplicate(client,setup_order):
    h,m,p,o=setup_order
    pay=client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':'unique-key-1'}).json['id']
    event={'event_id':'event-1','transaction_id':'tx-1','payment_request_id':pay,'merchant_id':m,'amount_paise':20000,'outcome':'SUCCESS'}
    raw=json.dumps(event).encode()
    url='/api/v1/webhooks/sandbox'
    assert client.post(url,data=raw,headers={'X-Webhook-Signature':'bad'}).status_code==401
    from flask import current_app
    with client.application.app_context(): sig=signature(raw)
    first=client.post(url,data=raw,headers={'X-Webhook-Signature':sig})
    assert first.json['status']=='VERIFIED'
    assert client.post(url,data=raw,headers={'X-Webhook-Signature':sig}).json['duplicate'] is True

def test_mismatched_authoritative_event(client,setup_order):
    h,m,p,o=setup_order
    pay=client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':'unique-key-2'}).json['id']
    event={'event_id':'event-2','transaction_id':'tx-2','payment_request_id':pay,'merchant_id':m,'amount_paise':1,'outcome':'SUCCESS'}
    raw=json.dumps(event).encode()
    with client.application.app_context(): sig=signature(raw)
    result=client.post('/api/v1/webhooks/sandbox',data=raw,headers={'X-Webhook-Signature':sig})
    assert result.json['status']=='SUSPICIOUS'
    assert client.get(f'/api/v1/orders/{o}',headers=h).json['status']=='CREATED'

def test_failed_payment(client,setup_order):
    h,m,p,o=setup_order
    pay=client.post('/api/v1/payments',json={'order_id':o},headers={**h,'Idempotency-Key':'unique-key-3'}).json['id']
    result=client.post(f'/api/v1/sandbox/payments/{pay}/simulate',json={'outcome':'FAILED'},headers={'X-API-Key':'admin-test'})
    assert result.json['status']=='FAILED'
    assert client.get(f'/api/v1/orders/{o}',headers=h).json['status']=='CREATED'
