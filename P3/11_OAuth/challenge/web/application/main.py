from flask import Flask
from flask_login import FlaskLoginClient

from application.login import Login
from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database
from application.routes import app as app_routes


app = Flask(__name__)
app.test_client_class = FlaskLoginClient
app.register_blueprint(app_routes)

app.config.from_object(ProductionConfig())

Logger(app)
Database(app)
Login(app)
