from os import urandom


class Config:
    FLASK_APP = "InfoSec Web"
    STATIC_FOLDER = "static"
    TEMPLATES_FOLDER = "templates"
    DATABASE_URI = "sqlite:////tmp/database_10_GraphQL.db"
    SECRET_KEY = urandom(32).hex()
    JWT_SECRET_KEY = urandom(32).hex()
    REFRESH_EXP_LENGTH = 30
    ACCESS_EXP_LENGTH = 10

    @property
    def FLAG(self):
        with open("flag.txt", "r") as file:
            return file.readline().rstrip()


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    FLASK_ENV = "production"
