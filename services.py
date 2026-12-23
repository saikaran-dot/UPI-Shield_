import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from flask import current_app
from . import db, APIError
from .models import Merchant, Product, Coupon, Order, OrderItem, PaymentRequest, ProviderTransaction, VerificationResult, WebhookEvent

MAX_AMOUNT = 100_000_000_00

def positive_int(value, name, maximum=MAX_AMOUNT):
    if type(value) is not int or not 0 < value <= maximum: raise APIError(f'{name} must be a positive integer <= {maximum}')
    return value

def fields(body, *required):
    if not isinstance(body, dict): raise APIError('JSON object required')
    if any(k not in body for k in required): raise APIError('Missing required fields: ' + ', '.join(k for k in required if k not in body))
    return body

def get(model, key):
    item = db.session.get(model, key)
    if not item: raise APIError(f'{model.__name__} not found', 404)
    return item

def create_order(body):
    fields(body, 'merchant_id', 'items')
    merchant = get(Merchant, positive_int(body['merchant_id'],'merchant_id'))
    items = body['items']
    if not isinstance(items, list) or not items or len(items)>100: raise APIError('items must be a nonempty list of at most 100')
    lines, subtotal = [], 0
    seen = set()
    for line in items:
        fields(line,'product_id','quantity')
        pid = positive_int(line['product_id'],'product_id')
        qty = positive_int(line['quantity'],'quantity',1000)
        if pid in seen: raise APIError('Duplicate product in order')
        seen.add(pid)
        product = get(Product,pid)
        if product.merchant_id != merchant.id or not product.active: raise APIError('Product unavailable for merchant')
        subtotal += product.price_paise*qty
        if subtotal > MAX_AMOUNT: raise APIError('Order amount exceeds limit')
        lines.append((product,qty))
    discount = 0
    if body.get('coupon') is not None:
        code = body['coupon']
        if not isinstance(code,str) or not code or len(code)>40: raise APIError('Invalid coupon')
        coupon = db.session.query(Coupon).filter_by(merchant_id=merchant.id,code=code).first()
        if not coupon or (coupon.expires_at and coupon.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc)):
            raise APIError('Coupon invalid or expired')
        discount = subtotal*coupon.percent_off//100
    amount = subtotal-discount
    if amount <= 0: raise APIError('Order amount must be positive')
    order = Order(merchant_id=merchant.id,amount_paise=amount,discount_paise=discount)
    db.session.add(order)
    db.session.flush()
    for product,qty in lines: db.session.add(OrderItem(order_id=order.id,product_id=product.id,quantity=qty,unit_price_paise=product.price_paise))
    db.session.commit()
    return order

def create_payment(body, key):
    fields(body,'order_id')
    if not isinstance(key,str) or not 8<=len(key)<=128: raise APIError('Idempotency-Key must be 8-128 characters')
    order = get(Order,positive_int(body['order_id'],'order_id'))
    existing = db.session.query(PaymentRequest).filter_by(idempotency_key=key).first()
    if existing:
        if existing.order_id != order.id: raise APIError('Idempotency key belongs to another order',409)
        return existing
    if order.status != 'CREATED': raise APIError('Order cannot accept a payment',409)
    active = db.session.query(PaymentRequest).filter_by(order_id=order.id).filter(PaymentRequest.status.in_(['PENDING','VERIFIED'])).first()
    if active: raise APIError('Order already has an active payment',409)
    payment = PaymentRequest(order_id=order.id,merchant_id=order.merchant_id,amount_paise=order.amount_paise,idempotency_key=key,expires_at=datetime.now(timezone.utc)+timedelta(minutes=15))
    db.session.add(payment)
    db.session.commit()
    return payment

def verify(payment, transaction=None):
    order = get(Order,payment.order_id)
    merchant = get(Merchant,payment.merchant_id)
    if order.merchant_id != merchant.id or payment.amount_paise != order.amount_paise:
        return 'REJECTED','Merchant or order amount mismatch'
    if payment.status == 'VERIFIED': return 'VERIFIED','Previously verified'
    if payment.status in ('FAILED','REJECTED'): return 'FAILED','Payment previously failed'
    if not transaction: return 'PENDING','Awaiting authoritative provider confirmation'
    if transaction.payment_request_id != payment.id or transaction.merchant_id != merchant.id or transaction.amount_paise != payment.amount_paise:
        return 'SUSPICIOUS','Provider transaction details mismatch'
    if transaction.outcome == 'FAILED': return 'FAILED','Provider reported failure'
    if transaction.outcome != 'SUCCESS': return 'REJECTED','Invalid provider outcome'
    if payment.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return 'SUSPICIOUS','Provider success arrived after expiration; reconciliation required'
    if order.status != 'CREATED': return 'SUSPICIOUS','Order is not payable'
    return 'VERIFIED','Provider confirmed matching transaction'

def record_verification(payment, transaction=None, commit=True):
    status, reason = verify(payment,transaction)
    if status == 'VERIFIED' and payment.status != 'VERIFIED':
        payment.status='VERIFIED'
        payment.transaction_id=transaction.transaction_id
        get(Order,payment.order_id).status='PAID'
    elif status in ('FAILED','REJECTED') and payment.status == 'PENDING': payment.status=status
    db.session.add(VerificationResult(payment_request_id=payment.id,status=status,reason=reason))
    if commit: db.session.commit()
    return status,reason

def signature(payload):
    return hmac.new(current_app.config['SANDBOX_SECRET'].encode(),payload,hashlib.sha256).hexdigest()

def process_webhook(raw, supplied_signature):
    if not isinstance(supplied_signature,str) or not hmac.compare_digest(signature(raw),supplied_signature): raise APIError('Invalid webhook signature',401)
    try: data = json.loads(raw)
    except (ValueError,UnicodeDecodeError): raise APIError('Invalid webhook JSON')
    fields(data,'event_id','transaction_id','payment_request_id','merchant_id','amount_paise','outcome')
    for key in ('event_id','transaction_id'):
        if not isinstance(data[key],str) or not 1<=len(data[key])<=128: raise APIError('Invalid '+key)
    for key in ('payment_request_id','merchant_id','amount_paise'): positive_int(data[key],key)
    if data['outcome'] not in ('SUCCESS','FAILED'): raise APIError('Invalid outcome')
    if db.session.query(WebhookEvent).filter_by(event_id=data['event_id']).first(): return {'duplicate':True}
    payment = db.session.query(PaymentRequest).filter_by(id=data['payment_request_id']).with_for_update().first()
    if not payment: raise APIError('Payment request not found',404)
    existing = db.session.query(ProviderTransaction).filter_by(transaction_id=data['transaction_id']).first()
    if existing:
        if (existing.payment_request_id,existing.merchant_id,existing.amount_paise,existing.outcome)!=(payment.id,data['merchant_id'],data['amount_paise'],data['outcome']):
            raise APIError('Conflicting transaction ID',409)
        transaction=existing
    else:
        transaction=ProviderTransaction(transaction_id=data['transaction_id'],payment_request_id=payment.id,merchant_id=data['merchant_id'],amount_paise=data['amount_paise'],outcome=data['outcome'])
        db.session.add(transaction)
        db.session.flush()
    db.session.add(WebhookEvent(event_id=data['event_id']))
    if payment.status == 'VERIFIED':
        if payment.transaction_id != transaction.transaction_id: raise APIError('Payment already verified with another transaction',409)
        status,reason='VERIFIED','Previously verified'
    else: status,reason=record_verification(payment,transaction,commit=False)
    db.session.commit()
    return {'status':status,'reason':reason,'duplicate':False}

def sandbox_event(payment, outcome):
    if outcome not in ('SUCCESS','FAILED'): raise APIError('Invalid sandbox outcome')
    data={'event_id':secrets.token_hex(16),'transaction_id':'sandbox_'+secrets.token_hex(16),'payment_request_id':payment.id,'merchant_id':payment.merchant_id,'amount_paise':payment.amount_paise,'outcome':outcome}
    raw=json.dumps(data,separators=(',',':')).encode()
    return process_webhook(raw,signature(raw))
