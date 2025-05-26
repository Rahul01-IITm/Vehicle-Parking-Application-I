from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config



app = Flask(__name__)

app.config.from_object(Config)
db = SQLAlchemy(app)

import models

import controllers.admin_routes
import controllers.authentication

from models import setup_database 



if __name__ == "__main__":

    with app.app_context():
        
        setup_database(app,db)
    app.run(debug=True)