from dotenv import load_dotenv
load_dotenv()
from upi_shield import create_app, db
from upi_shield import models
app=create_app()
with app.app_context():
    db.create_all()
    print('Database schema created')
