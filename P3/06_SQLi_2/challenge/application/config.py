from os import urandom


class Config:
    FLASK_APP = "InfoSec Web"
    STATIC_FOLDER = "static"
    TEMPLATES_FOLDER = "templates"
    DATABASE_URI = "sqlite:////tmp/database_06_SQLi2.db"
    SECRET_KEY = urandom(32).hex()

    @property
    def FLAG(self):
        with open("flag.txt", "r") as file:
            return file.readline().rstrip()


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    FLASK_ENV = "production"
