"""MariaDB schema mapped to existing integer-paise payment services."""
from datetime import datetime, timezone
from sqlalchemy import Computed, CheckConstraint, Index, text
from . import db

def now(): return datetime.now(timezone.utc)

class TimestampMixin:
    created_at = db.Column(db.DateTime, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at = db.Column(db.DateTime, nullable=False, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP'))

class User(TimestampMixin,db.Model):
    __tablename__='users'
    id=db.Column(db.Integer,primary_key=True)
    email=db.Column(db.String(254),nullable=False,unique=True)
    display_name=db.Column(db.String(120),nullable=False)
    password_hash=db.Column(db.String(255),nullable=True)
    role=db.Column(db.String(20),nullable=False,server_default='CUSTOMER')
    status=db.Column(db.String(20),nullable=False,server_default='ACTIVE')

class Merchant(TimestampMixin,db.Model):
    __tablename__='merchants'
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(120),nullable=False)
    upi_id=db.Column(db.String(255),nullable=False,unique=True)
    owner_user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=True)
    status=db.Column(db.String(20),nullable=False,server_default='ACTIVE')
    __table_args__=(Index('ix_merchants_owner_status','owner_user_id','status'),)

class Product(TimestampMixin,db.Model):
    __tablename__='products'
    id=db.Column(db.Integer,primary_key=True)
    merchant_id=db.Column(db.Integer,db.ForeignKey('merchants.id'),nullable=False,index=True)
    name=db.Column(db.String(160),nullable=False)
    price_paise=db.Column(db.BigInteger,nullable=False)
    price=db.Column(db.Numeric(12,2),Computed('price_paise / 100.0',persisted=True))
    active=db.Column(db.Boolean,nullable=False,default=True,server_default=text('1'))
    __table_args__=(CheckConstraint('price_paise > 0 AND price_paise <= 999999999999',name='ck_product_price'),Index('ix_products_merchant_active','merchant_id','active'),Index('ix_products_name','name'))

class Coupon(TimestampMixin,db.Model):
    __tablename__='coupons'
    id=db.Column(db.Integer,primary_key=True)
    merchant_id=db.Column(db.Integer,db.ForeignKey('merchants.id'),nullable=False)
    code=db.Column(db.String(40),nullable=False)
    percent_off=db.Column(db.Integer,nullable=False)
    expires_at=db.Column(db.DateTime,nullable=True)
    __table_args__=(db.UniqueConstraint('merchant_id','code',name='uq_merchant_coupon'),CheckConstraint('percent_off BETWEEN 0 AND 99',name='ck_coupon_percent'),Index('ix_coupons_expiry','expires_at'))

class Order(TimestampMixin,db.Model):
    __tablename__='orders'
    id=db.Column(db.Integer,primary_key=True)
    merchant_id=db.Column(db.Integer,db.ForeignKey('merchants.id'),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=True)
    amount_paise=db.Column(db.BigInteger,nullable=False)
    amount=db.Column(db.Numeric(12,2),Computed('amount_paise / 100.0',persisted=True))
    discount_paise=db.Column(db.BigInteger,nullable=False,default=0,server_default=text('0'))
    discount=db.Column(db.Numeric(12,2),Computed('discount_paise / 100.0',persisted=True))
    status=db.Column(db.String(20),nullable=False,default='CREATED',server_default='CREATED')
    items=db.relationship('OrderItem',lazy='selectin')
    __table_args__=(CheckConstraint('amount_paise > 0 AND amount_paise <= 999999999999',name='ck_order_amount'),CheckConstraint('discount_paise >= 0',name='ck_order_discount'),Index('ix_orders_merchant_status','merchant_id','status'),Index('ix_orders_user_created','user_id','created_at'))

class OrderItem(TimestampMixin,db.Model):
    __tablename__='order_items'
    id=db.Column(db.Integer,primary_key=True)
    order_id=db.Column(db.Integer,db.ForeignKey('orders.id'),nullable=False,index=True)
    product_id=db.Column(db.Integer,db.ForeignKey('products.id'),nullable=False)
    quantity=db.Column(db.Integer,nullable=False)
    unit_price_paise=db.Column(db.BigInteger,nullable=False)
    unit_price=db.Column(db.Numeric(12,2),Computed('unit_price_paise / 100.0',persisted=True))
    __table_args__=(CheckConstraint('quantity BETWEEN 1 AND 1000',name='ck_item_quantity'),CheckConstraint('unit_price_paise > 0',name='ck_item_price'),db.UniqueConstraint('order_id','product_id',name='uq_order_product'))

class PaymentRequest(TimestampMixin,db.Model):
    __tablename__='payment_requests'
    id=db.Column(db.Integer,primary_key=True)
    order_id=db.Column(db.Integer,db.ForeignKey('orders.id'),nullable=False,index=True)
    merchant_id=db.Column(db.Integer,db.ForeignKey('merchants.id'),nullable=False)
    amount_paise=db.Column(db.BigInteger,nullable=False)
    amount=db.Column(db.Numeric(12,2),Computed('amount_paise / 100.0',persisted=True))
    idempotency_key=db.Column(db.String(128),nullable=False,unique=True)
    status=db.Column(db.String(20),nullable=False,default='PENDING',server_default='PENDING')
    expires_at=db.Column(db.DateTime,nullable=False)
    transaction_id=db.Column(db.String(128),unique=True)
    __table_args__=(CheckConstraint('amount_paise > 0',name='ck_request_amount'),Index('ix_payment_requests_merchant_status','merchant_id','status'),Index('ix_payment_requests_expiry','expires_at'))

class ProviderTransaction(TimestampMixin,db.Model):
    __tablename__='payment_transactions'
    id=db.Column(db.Integer,primary_key=True)
    transaction_id=db.Column(db.String(128),nullable=False,unique=True)
    payment_request_id=db.Column(db.Integer,db.ForeignKey('payment_requests.id'),nullable=False,index=True)
    merchant_id=db.Column(db.Integer,db.ForeignKey('merchants.id'),nullable=False)
    amount_paise=db.Column(db.BigInteger,nullable=False)
    amount=db.Column(db.Numeric(12,2),Computed('amount_paise / 100.0',persisted=True))
    outcome=db.Column(db.String(20),nullable=False)
    __table_args__=(CheckConstraint('amount_paise > 0',name='ck_transaction_amount'),Index('ix_transactions_merchant_created','merchant_id','created_at'))

class VerificationResult(db.Model):
    __tablename__='verification_results'
    id=db.Column(db.Integer,primary_key=True)
    payment_request_id=db.Column(db.Integer,db.ForeignKey('payment_requests.id'),nullable=False)
    status=db.Column(db.String(20),nullable=False)
    reason=db.Column(db.String(255),nullable=False)
    created_at=db.Column(db.DateTime,default=now,nullable=False,server_default=text('CURRENT_TIMESTAMP'))
    __table_args__=(Index('ix_verification_request_history','payment_request_id','created_at'),)

class AuditLog(db.Model):
    __tablename__='audit_logs'
    id=db.Column(db.BigInteger,primary_key=True)
    actor_user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=True)
    merchant_id=db.Column(db.Integer,db.ForeignKey('merchants.id'),nullable=True)
    action=db.Column(db.String(80),nullable=False)
    entity_type=db.Column(db.String(50),nullable=False)
    entity_id=db.Column(db.String(80),nullable=False)
    details=db.Column(db.JSON,nullable=True)
    created_at=db.Column(db.DateTime,nullable=False,server_default=text('CURRENT_TIMESTAMP'))
    __table_args__=(Index('ix_audit_entity','entity_type','entity_id'),Index('ix_audit_created','created_at'))

class QuizQuestion(TimestampMixin,db.Model):
    __tablename__='quiz_questions'
    id=db.Column(db.Integer,primary_key=True)
    question=db.Column(db.String(500),nullable=False)
    option_a=db.Column(db.String(255),nullable=False)
    option_b=db.Column(db.String(255),nullable=False)
    option_c=db.Column(db.String(255),nullable=False)
    option_d=db.Column(db.String(255),nullable=False)
    correct_option=db.Column(db.String(1),nullable=False)
    explanation=db.Column(db.String(1000),nullable=False)
    active=db.Column(db.Boolean,nullable=False,server_default=text('1'))
    __table_args__=(CheckConstraint("correct_option IN ('A','B','C','D')",name='ck_correct_option'),)

class QuizAttempt(db.Model):
    __tablename__='quiz_attempts'
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    question_id=db.Column(db.Integer,db.ForeignKey('quiz_questions.id'),nullable=False)
    selected_option=db.Column(db.String(1),nullable=False)
    is_correct=db.Column(db.Boolean,nullable=False)
    created_at=db.Column(db.DateTime,nullable=False,server_default=text('CURRENT_TIMESTAMP'))
    __table_args__=(Index('ix_quiz_attempts_user_created','user_id','created_at'),)

class WebhookEvent(db.Model):
    __tablename__='webhook_events'
    id=db.Column(db.Integer,primary_key=True)
    event_id=db.Column(db.String(128),unique=True,nullable=False)
    received_at=db.Column(db.DateTime,default=now,nullable=False,server_default=text('CURRENT_TIMESTAMP'))
