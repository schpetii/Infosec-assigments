from os import urandom


class Config:
    FLASK_APP = "InfoSec Web"
    STATIC_FOLDER = "static"
    TEMPLATES_FOLDER = "templates"
    DATABASE_URI = "sqlite:////tmp/database_08_XSS2.db"
    SECRET_KEY = urandom(32).hex()
    SESSION_COOKIE_HTTPONLY = False
    SAFEGUARD_MODE = True


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    FLASK_ENV = "production"
