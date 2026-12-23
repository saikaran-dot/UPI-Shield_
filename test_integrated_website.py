"""One application serves both connected website modules."""
from upi_shield import create_app,db
from upi_shield.models import Merchant,Product,QuizQuestion
from upi_shield.awareness_content import QUESTIONS

def test_unified_navigation_and_data():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','SECRET_KEY':'test-unified','MERCHANT_API_KEY':'merchant-test','SANDBOX_ADMIN_KEY':'admin-test','SANDBOX_SECRET':'signing-test','STOREFRONT_MERCHANT_ID':1,'STOREFRONT_DEMO_MODE':True})
    with app.app_context():
        db.create_all()
        db.session.add(Merchant(id=1,name='Test Store',upi_id='test@invalid'))
        db.session.add(Product(id=1,merchant_id=1,name='Demo Product',price_paise=5000))
        q=QUESTIONS[0]
        db.session.add(QuizQuestion(id=1,question=q[0],option_a=q[1],option_b=q[2],option_c=q[3],option_d=q[4],correct_option=q[5],explanation=q[6]))
        db.session.commit()
        client=app.test_client()
        store=client.get('/')
        assert store.status_code==200 and b'/awareness' in store.data
        academy=client.get('/awareness')
        assert academy.status_code==200 and b'Merchant Store' in academy.data
        assert client.get('/store-api/catalog').json['products'][0]['name']=='Demo Product'
        assert client.get('/awareness-api/topics').status_code==200
        assert client.get('/assets/storefront.js').status_code==200
        assert client.get('/assets/awareness.js').status_code==200
        db.session.remove();db.drop_all()
