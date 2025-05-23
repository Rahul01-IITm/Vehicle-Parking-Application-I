from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config



app = Flask(__name__)

app.config.from_object(Config)
db = SQLAlchemy(app)

import controllers.admin_routes
import controllers.authentication

from models import setup_database , Admin



if __name__ == "__main__":

    with app.app_context():
        db.create_all()
        print("database tables checked.")
        setup_database(app,db)
    app.run(debug=True)



#testing git push , pull , add