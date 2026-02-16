from os import urandom


class Config:
    FLASK_APP = "InfoSec Web"
    STATIC_FOLDER = "static"
    TEMPLATES_FOLDER = "templates"
    SECRET_KEY = urandom(32).hex()
    HMAC_KEY = urandom(32).hex()


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    FLASK_ENV = "production"
