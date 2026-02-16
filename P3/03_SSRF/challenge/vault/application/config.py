from os import urandom


class Config:
    FLASK_APP = "InfoSec Vault"
    SECRET_KEY = urandom(32).hex()

    @property
    def FLAG(self):
        with open("flag.txt", "r") as file:
            return file.readline().rstrip()


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    FLASK_ENV = "production"
    DB_SERVER = "192.168.19.32"

    # OAuth
    OAUTH_GOOGLE_ID = "36343525235307-9pfnevu83252352pkqarfr6r94.apps.googleusercontent.com"
    OAUTH_GOOGLE_SECRET = "bXoh744q3452AAfTC5i_bE9u"

    # Development Server
    OAUTH_DEV_SERVER_ID = "2213443523528840"
    OAUTH_DEV_SERVER_SECRET = "86436349acc1b3f3a5aab9d0e5c9d7"

    # Amazon S3 Bucket
    AWS_S3_ACCESS_ID = "AKIKLALEFEEEAFGWBMFXC6G"
    AWS_S3_ACCESS_SECRET = "ZxWS3ila3e0B358923523kZiIAADuw346346w7x5cga"
