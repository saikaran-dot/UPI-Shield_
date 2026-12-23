from pathlib import Path
from decimal import Decimal
from sqlalchemy import text
from upi_shield import create_app,db
from upi_shield import models

def test_seed_and_decimal_views():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','SECRET_KEY':'seed-test','MERCHANT_API_KEY':'key','SANDBOX_SECRET':'secret','SANDBOX_ADMIN_KEY':'admin'})
    with app.app_context():
        db.create_all()
        sql=Path(__file__).resolve().parents[1].joinpath('seed.sql').read_text()
        statements=[s.strip() for s in sql.split(';') if s.strip()]
        for stmt in statements:
            if stmt.startswith('--'): stmt='\n'.join(line for line in stmt.splitlines() if not line.lstrip().startswith('--')).strip()
            if not stmt or stmt.upper().startswith(('USE ','START TRANSACTION','COMMIT')): continue
            db.session.execute(text(stmt))
        db.session.commit()
        assert db.session.query(models.Merchant).count()==2
        assert db.session.query(models.Product).count()==6
        assert db.session.query(models.VerificationResult).count()==5
        assert db.session.get(models.Order,1).amount==Decimal('898.20')
        assert db.session.get(models.Product,1).price==Decimal('2499.00')
        assert db.session.query(models.ProviderTransaction).filter_by(transaction_id='seed_tx_success_001').count()==1
        db.session.remove();db.drop_all()
