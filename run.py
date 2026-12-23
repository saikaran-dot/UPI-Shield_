from dotenv import load_dotenv
load_dotenv()
from upi_shield import create_app, db
from upi_shield import models
app=create_app()
if __name__=='__main__':
    app.run(debug=False)
