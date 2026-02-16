from flask import Flask

from application.login import Login
from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database
from application.routes import app as routes

app = Flask(__name__)
app.register_blueprint(routes)
app.config.from_object(ProductionConfig())

Logger(app)
Database(app)
Login(app)
