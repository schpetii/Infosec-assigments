from flask import Flask

from application.logger import Logger
from application.config import ProductionConfig

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)


@app.route("/")
def index():
    return "Vault is ready"


@app.route("/credentials")
def config():
    return [(str(x), str(y)) for x, y in app.config.items()]
