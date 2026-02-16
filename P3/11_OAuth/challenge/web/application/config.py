from os import urandom


class Config:
    FLASK_APP = "InfoSec Web"
    STATIC_FOLDER = "static"
    TEMPLATES_FOLDER = "templates"
    DATABASE_URI = "sqlite:////tmp/database_11_OAuth.db"
    SECRET_KEY = urandom(32).hex()
    OAUTH_PROVIDER_DATA = {
        'client_id': 'infosec-web',
        'client_secret': 'q8YxJy06QJbt4JBpOICke5QuZyJOVJyFfOTQhRvUbebPkeBAfR',
        'authorize_url': 'https://localhost:8012/api/oidc/authorize',
        'token_url': 'https://authelia:8012/api/oidc/token',
        'userinfo_url': 'https://authelia:8012/api/oidc/userinfo',
        'revocation_url': 'https://authelia:8012/api/oidc/revocation'
    }


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    FLASK_ENV = "production"
