"""Sandbox-only payment bridge; provider-test adapter interface is deliberately fail-closed."""
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Protocol
from flask import current_app
from . import APIError, db
from .models import Merchant, Order, PaymentRequest, ProviderTransaction, VerificationResult
from .services import get, process_webhook, signature, verify

SCENARIOS = frozenset({'SUCCESS','FAILED','PENDING','AMOUNT_MISMATCH','MERCHANT_MISMATCH','DUPLICATE_TRANSACTION','EXPIRED_REQUEST'})

class ProviderTestAdapter(Protocol):
    """Contract for a future explicitly authorized test provider, never a live payment adapter."""
    def create_test_payment(self, payment_request_id: int, amount_paise: int, merchant_id: int) -> dict: ...
    def verify_test_event(self, raw: bytes, signature_header: str) -> dict: ...

def ensure_sandbox_mode():
    if current_app.config['PAYMENT_MODE'] != 'sandbox':
        raise APIError('Sandbox operations are disabled outside sandbox mode',403)

def latest_status(payment: PaymentRequest) -> dict:
    latest = VerificationResult.query.filter_by(payment_request_id=payment.id).order_by(VerificationResult.id.desc()).first()
    status, reason = (latest.status,latest.reason) if latest else verify(payment)
    return {'payment_request_id':payment.id,'order_id':payment.order_id,'status':status,'reason':reason,'transaction_id':payment.transaction_id}

def sandbox_simulate(payment_id: int, scenario: str) -> dict:
    """Privileged deterministic scenario selection with cryptographically random event and transaction IDs."""
    ensure_sandbox_mode()
    if scenario not in SCENARIOS: raise APIError('Unsupported sandbox scenario')
    payment = db.session.query(PaymentRequest).filter_by(id=payment_id).with_for_update().first()
    if not payment: raise APIError('Payment request not found',404)
    order=get(Order,payment.order_id)
    merchant=get(Merchant,payment.merchant_id)
    if order.merchant_id!=merchant.id or payment.amount_paise!=order.amount_paise:
        raise APIError('Payment request does not match merchant/order',409)
    if scenario=='PENDING': return latest_status(payment)
    if payment.status!='PENDING': raise APIError('Payment request is no longer pending',409)
    alternate=None
    if scenario=='MERCHANT_MISMATCH':
        alternate=Merchant.query.filter(Merchant.id!=merchant.id).first()
        if not alternate: raise APIError('MERCHANT_MISMATCH requires a second sandbox merchant',409)
    existing=None
    if scenario=='DUPLICATE_TRANSACTION':
        existing=ProviderTransaction.query.order_by(ProviderTransaction.id).first()
        if not existing: raise APIError('DUPLICATE_TRANSACTION requires an existing sandbox transaction',409)
        if existing.payment_request_id==payment.id: raise APIError('Duplicate scenario requires a different payment request',409)
    if scenario=='EXPIRED_REQUEST':
        payment.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
        db.session.flush()
    event={
        'event_id':'sb_evt_'+secrets.token_hex(16),
        'transaction_id':existing.transaction_id if existing else 'sb_tx_'+secrets.token_hex(16),
        'payment_request_id':payment.id,
        'merchant_id':alternate.id if alternate else merchant.id,
        'amount_paise':payment.amount_paise+1 if scenario=='AMOUNT_MISMATCH' else payment.amount_paise,
        'outcome':'FAILED' if scenario=='FAILED' else 'SUCCESS',
    }
    raw=json.dumps(event,sort_keys=True,separators=(',',':')).encode('utf-8')
    # Signed by the simulated provider; the verifier still performs all authoritative checks.
    try:
        result=process_webhook(raw,signature(raw))
    except APIError:
        db.session.rollback()
        raise
    return {**latest_status(payment), 'scenario':scenario, 'event_id':event['event_id'], 'event_result':result}
