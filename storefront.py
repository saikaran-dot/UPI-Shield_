"""Same-origin demonstration storefront. No merchant or sandbox secrets reach browsers."""
import hmac
import secrets
from functools import wraps
from flask import Blueprint, current_app, jsonify, render_template, request, session
from . import APIError, db
from .models import Merchant, Product, Coupon, Order, PaymentRequest, VerificationResult
from .services import create_order, create_payment, get, positive_int, verify
from .payment_bridge import sandbox_simulate

shop = Blueprint('shop', __name__, template_folder='templates', static_folder='static', static_url_path='/assets')

def merchant_id():
    mid = current_app.config.get('STOREFRONT_MERCHANT_ID')
    if not mid: raise APIError('Storefront merchant not configured',503)
    get(Merchant, int(mid))
    return int(mid)

def require_csrf(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        token=request.headers.get('X-CSRF-Token','')
        expected=session.get('csrf','')
        if not expected or not hmac.compare_digest(token,expected): raise APIError('Invalid CSRF token',403)
        return fn(*args, **kwargs)
    return wrapped

def payload():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): raise APIError('JSON object required')
    return data

def owned_order(order_id):
    if order_id not in session.get('orders',[]): raise APIError('Order not found in this session',404)
    order=get(Order,order_id)
    if order.merchant_id!=merchant_id(): raise APIError('Order not found',404)
    return order

def owned_payment(payment_id):
    p=get(PaymentRequest,payment_id)
    owned_order(p.order_id)
    return p

@shop.get('/')
def index():
    if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(32)
    return render_template('storefront.html', csrf=session['csrf'], demo=bool(current_app.config.get('STOREFRONT_DEMO_MODE',False)))

@shop.get('/store-api/catalog')
def catalog():
    mid=merchant_id()
    m=get(Merchant,mid)
    products=Product.query.filter_by(merchant_id=mid,active=True).order_by(Product.id).all()
    return jsonify(merchant={'name':m.name,'upi_id':m.upi_id},products=[{'id':p.id,'name':p.name,'price_paise':p.price_paise} for p in products])

@shop.post('/store-api/quote')
@require_csrf
def quote():
    """Read-only price quote; no coupon redemption or order is created."""
    data=payload()
    items=data.get('items')
    if not isinstance(items,list) or not items or len(items)>100: raise APIError('Invalid items')
    seen=set(); subtotal=0
    for line in items:
        if not isinstance(line,dict): raise APIError('Invalid item')
        pid=positive_int(line.get('product_id'),'product_id')
        qty=positive_int(line.get('quantity'),'quantity',1000)
        if pid in seen: raise APIError('Duplicate product')
        seen.add(pid)
        p=get(Product,pid)
        if p.merchant_id!=merchant_id() or not p.active: raise APIError('Product unavailable')
        subtotal+=p.price_paise*qty
        if subtotal>10_000_000_000: raise APIError('Amount exceeds limit')
    discount=0
    code=data.get('coupon')
    if code:
        if not isinstance(code,str) or len(code)>40: raise APIError('Invalid coupon')
        c=Coupon.query.filter_by(merchant_id=merchant_id(),code=code).first()
        from datetime import datetime,timezone
        if not c or (c.expires_at and c.expires_at.replace(tzinfo=timezone.utc)<=datetime.now(timezone.utc)): raise APIError('Invalid or expired coupon')
        discount=subtotal*c.percent_off//100
    return jsonify(subtotal_paise=subtotal,discount_paise=discount,total_paise=subtotal-discount)

@shop.post('/store-api/orders')
@require_csrf
def checkout():
    data=payload()
    order=create_order({'merchant_id':merchant_id(),'items':data.get('items'),'coupon':data.get('coupon')})
    orders=session.get('orders',[])
    orders.append(order.id)
    session['orders']=orders[-30:]
    return jsonify(id=order.id,amount_paise=order.amount_paise,discount_paise=order.discount_paise,status=order.status),201

@shop.get('/store-api/orders/<int:order_id>')
def order_status(order_id):
    o=owned_order(order_id)
    return jsonify(id=o.id,amount_paise=o.amount_paise,discount_paise=o.discount_paise,status=o.status)

@shop.post('/store-api/orders/<int:order_id>/payments')
@require_csrf
def payment_create(order_id):
    owned_order(order_id)
    key=request.headers.get('Idempotency-Key')
    p=create_payment({'order_id':order_id},key)
    return jsonify(id=p.id,order_id=p.order_id,amount_paise=p.amount_paise,status=p.status),201

@shop.get('/store-api/payments/<int:payment_id>')
def payment_status(payment_id):
    p=owned_payment(payment_id)
    last=VerificationResult.query.filter_by(payment_request_id=p.id).order_by(VerificationResult.id.desc()).first()
    status,reason=(last.status,last.reason) if last else verify(p)
    return jsonify(id=p.id,status=status,reason=reason)

@shop.post('/store-api/payments/<int:payment_id>/simulate')
@require_csrf
def simulate(payment_id):
    if not current_app.config.get('STOREFRONT_DEMO_MODE',False): raise APIError('Sandbox simulation disabled',403)
    p=owned_payment(payment_id)
    data=payload()
    return jsonify(sandbox_simulate(p.id,data.get('outcome')))
