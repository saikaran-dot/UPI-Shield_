import logging
import os
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

db = SQLAlchemy()

class APIError(Exception):
    def __init__(self, message, status=400):
        self.message, self.status = message, status

def create_app(config=None):
    app = Flask(__name__)
    app.config.update(SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'mysql+pymysql://upi:upi@localhost:3306/upi_shield_db'), SQLALCHEMY_TRACK_MODIFICATIONS=False, JSON_SORT_KEYS=False, SECRET_KEY=os.getenv('FLASK_SECRET_KEY', ''), MERCHANT_API_KEY=os.getenv('MERCHANT_API_KEY', ''), SANDBOX_SECRET=os.getenv('SANDBOX_SECRET', ''), SANDBOX_ADMIN_KEY=os.getenv('SANDBOX_ADMIN_KEY', ''), STOREFRONT_MERCHANT_ID=os.getenv('STOREFRONT_MERCHANT_ID', ''), STOREFRONT_DEMO_MODE=os.getenv('STOREFRONT_DEMO_MODE', 'false').lower()=='true', PAYMENT_MODE=os.getenv('PAYMENT_MODE','sandbox'))
    if config: app.config.update(config)
    if app.config['PAYMENT_MODE'] not in ('sandbox','provider_test'):
        raise RuntimeError('PAYMENT_MODE must be sandbox or provider_test')
    if app.config['PAYMENT_MODE']=='provider_test' and not app.config.get('AUTHORIZED_PROVIDER_TEST_ADAPTER'):
        raise RuntimeError('provider_test requires an explicitly configured authorized test adapter')
    if app.config['PAYMENT_MODE']!='sandbox' and app.config.get('STOREFRONT_DEMO_MODE'):
        raise RuntimeError('Storefront sandbox simulation cannot be enabled in provider_test mode')
    if not app.config['TESTING'] and not all(app.config[k] for k in ('MERCHANT_API_KEY','SANDBOX_SECRET','SANDBOX_ADMIN_KEY','SECRET_KEY')):
        raise RuntimeError('MERCHANT_API_KEY, SANDBOX_SECRET, SANDBOX_ADMIN_KEY and FLASK_SECRET_KEY are required')
    db.init_app(app)
    from .routes import api
    app.register_blueprint(api, url_prefix='/api/v1')
    from .storefront import shop
    app.register_blueprint(shop)
    from .awareness import awareness
    app.register_blueprint(awareness)
    @app.errorhandler(APIError)
    def api_error(e): return jsonify(error={'message':e.message}), e.status
    @app.errorhandler(HTTPException)
    def http_error(e): return jsonify(error={'message':e.description}), e.code
    @app.errorhandler(IntegrityError)
    def integrity_error(e):
        db.session.rollback()
        return jsonify(error={'message':'Conflicting or invalid database record'}), 409
    @app.errorhandler(SQLAlchemyError)
    def database_error(e):
        db.session.rollback()
        app.logger.exception('database_failure')
        return jsonify(error={'message':'Database operation failed'}), 503
    @app.after_request
    def log_request(response):
        app.logger.info('request', extra={'method':request.method,'path':request.path,'status':response.status_code})
        return response
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    return app
