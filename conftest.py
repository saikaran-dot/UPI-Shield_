import pytest
from upi_shield import create_app, db
from upi_shield import models

@pytest.fixture
def client():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','MERCHANT_API_KEY':'merchant-test','SANDBOX_ADMIN_KEY':'admin-test','SANDBOX_SECRET':'signing-test'})
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()

@pytest.fixture
def setup_order(client):
    h={'X-API-Key':'merchant-test'}
    merchant=client.post('/api/v1/merchants',json={'name':'Store','upi_id':'store@upi'},headers=h).json['id']
    product=client.post('/api/v1/products',json={'merchant_id':merchant,'name':'Book','price_paise':10000},headers=h).json['id']
    order=client.post('/api/v1/orders',json={'merchant_id':merchant,'items':[{'product_id':product,'quantity':2}]},headers=h).json['id']
    return h,merchant,product,order
