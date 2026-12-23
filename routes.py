import hmac
from functools import wraps
from flask import Blueprint, request, jsonify, current_app
from . import db, APIError
from .models import Merchant, Product, Coupon, Order, PaymentRequest, ProviderTransaction, VerificationResult
from .services import fields, positive_int, get, create_order, create_payment, verify, process_webhook, sandbox_event
from .payment_bridge import sandbox_simulate, latest_status, ensure_sandbox_mode

api=Blueprint('api',__name__)
def auth(config_key='MERCHANT_API_KEY'):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            expected=current_app.config[config_key]
            supplied=request.headers.get('X-API-Key','')
            if not expected or not hmac.compare_digest(expected,supplied): raise APIError('Unauthorized',401)
            return fn(*args,**kwargs)
        return wrapped
    return deco

def body():
    if not request.is_json: raise APIError('application/json required',415)
    return fields(request.get_json(silent=True))

def text(value,name,maxlen):
    if not isinstance(value,str) or not value.strip() or len(value)>maxlen: raise APIError('Invalid '+name)
    return value.strip()

@api.post('/merchants')
@auth()
def merchant_create():
    data=fields(body(),'name','upi_id')
    name=text(data['name'],'name',120)
    upi=text(data['upi_id'],'upi_id',255)
    if '@' not in upi or upi.startswith('@') or upi.endswith('@'): raise APIError('Invalid UPI ID')
    merchant=Merchant(name=name,upi_id=upi)
    db.session.add(merchant); db.session.commit()
    return jsonify(id=merchant.id,name=merchant.name,upi_id=merchant.upi_id),201

@api.get('/merchants/<int:merchant_id>')
@auth()
def merchant_get(merchant_id):
    m=get(Merchant,merchant_id)
    return jsonify(id=m.id,name=m.name,upi_id=m.upi_id)

@api.post('/products')
@auth()
def product_create():
    data=fields(body(),'merchant_id','name','price_paise')
    mid=positive_int(data['merchant_id'],'merchant_id'); get(Merchant,mid)
    product=Product(merchant_id=mid,name=text(data['name'],'name',160),price_paise=positive_int(data['price_paise'],'price_paise'))
    db.session.add(product); db.session.commit()
    return jsonify(id=product.id,merchant_id=mid,price_paise=product.price_paise),201

@api.get('/merchants/<int:merchant_id>/products')
@auth()
def products(merchant_id):
    get(Merchant,merchant_id)
    return jsonify(products=[{'id':p.id,'name':p.name,'price_paise':p.price_paise} for p in Product.query.filter_by(merchant_id=merchant_id,active=True).all()])

@api.post('/coupons')
@auth()
def coupon_create():
    data=fields(body(),'merchant_id','code','percent_off')
    mid=positive_int(data['merchant_id'],'merchant_id'); get(Merchant,mid)
    pct=data['percent_off']
    if type(pct) is not int or not 0<=pct<=99: raise APIError('percent_off must be 0-99')
    coupon=Coupon(merchant_id=mid,code=text(data['code'],'code',40),percent_off=pct)
    db.session.add(coupon); db.session.commit()
    return jsonify(id=coupon.id,code=coupon.code),201

@api.post('/orders')
@auth()
def order_create():
    o=create_order(body())
    return jsonify(id=o.id,merchant_id=o.merchant_id,amount_paise=o.amount_paise,discount_paise=o.discount_paise,status=o.status),201

@api.get('/orders/<int:order_id>')
@auth()
def order_get(order_id):
    o=get(Order,order_id)
    return jsonify(id=o.id,merchant_id=o.merchant_id,amount_paise=o.amount_paise,status=o.status,items=[{'product_id':i.product_id,'quantity':i.quantity,'unit_price_paise':i.unit_price_paise} for i in o.items])

@api.post('/payments')
@auth()
def payment_create():
    p=create_payment(body(),request.headers.get('Idempotency-Key'))
    return jsonify(id=p.id,order_id=p.order_id,amount_paise=p.amount_paise,status=p.status,expires_at=p.expires_at.isoformat()),201

@api.get('/payments/<int:payment_id>')
@auth()
def payment_get(payment_id):
    p=get(PaymentRequest,payment_id)
    return jsonify(id=p.id,order_id=p.order_id,status=p.status,amount_paise=p.amount_paise)

@api.get('/payments/<int:payment_id>/verification')
@auth()
def verification(payment_id):
    p=get(PaymentRequest,payment_id)
    transaction=ProviderTransaction.query.filter_by(transaction_id=p.transaction_id).first() if p.transaction_id else None
    latest=VerificationResult.query.filter_by(payment_request_id=p.id).order_by(VerificationResult.id.desc()).first()
    status,reason=(latest.status,latest.reason) if latest else verify(p,transaction)
    return jsonify(status=status,reason=reason)

@api.post('/webhooks/sandbox')
def webhook():
    ensure_sandbox_mode()
    return jsonify(process_webhook(request.get_data(),request.headers.get('X-Webhook-Signature')))

@api.post('/sandbox/payments/<int:payment_id>/simulate')
@auth('SANDBOX_ADMIN_KEY')
def simulate(payment_id):
    data=fields(body(),'outcome')
    result=sandbox_simulate(payment_id,data['outcome'])
    return jsonify(status=result['status'],reason=result['reason'],payment_request_id=result['payment_request_id'])

@api.post('/bridge/payments/<int:payment_id>/simulate')
@auth('SANDBOX_ADMIN_KEY')
def bridge_simulate(payment_id):
    data=fields(body(),'scenario')
    if not isinstance(data['scenario'],str): raise APIError('Invalid scenario')
    return jsonify(sandbox_simulate(payment_id,data['scenario']))

@api.get('/bridge/payments/<int:payment_id>/status')
@auth()
def bridge_status(payment_id):
    return jsonify(latest_status(get(PaymentRequest,payment_id)))
