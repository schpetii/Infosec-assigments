import os
from flask_login import UserMixin
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

Base = declarative_base()
ADMIN_PASS = os.urandom(32).hex()


class User(UserMixin, Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)
    email = Column(String(64), nullable=False)
    oauth_token = Column(String(128), nullable=True)
    oauth_name = Column(String(64), nullable=True)

    def __init__(self, username, password, email=None, oauth_token=None, oauth_name='None'):
        self.username = username
        self.password = password
        if email:
            self.email = email
        else:
            self.email = f'{username}@infosec-web.at'
        self.oauth_token = oauth_token
        self.oauth_name = oauth_name

    @staticmethod
    def get_all(username=None):
        with Session(Database.instance().engine) as session:
            if username:
                return session.query(User).filter_by(username=username).first()
            else:
                return session.query(User).all()

    @staticmethod
    def get_user_by_id(uid):
        with Session(Database.instance().engine) as session:
            return session.query(User).filter_by(id=uid).first()

    @staticmethod
    def get_user_by_oauth_token(token):
        with Session(Database.instance().engine) as session:
            return session.query(User).filter_by(oauth_token=token).first()

    @staticmethod
    def insert_into_database(user):
        with Session(Database.instance().engine) as session:
            session.add(user)
            session.commit()

    @staticmethod
    def update_oauth_connection_token(uid, oauth_uid):
        with Session(Database.instance().engine) as session:
            session.query(User).filter_by(id=uid).update(
                {
                    User.oauth_token: oauth_uid,
                    User.oauth_name: 'Authelia SSO Service'
                })
            session.commit()


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    message = Column(String(128), nullable=False)
    email = Column(String(64), nullable=False)
    name = Column(String(64), nullable=False)

    def __init__(self, message, email, name):
        self.message = message
        self.email = email
        self.name = name

    @staticmethod
    def get_last_message():
        with Session(Database.instance().engine) as session:
            return session.query(Message.message).order_by(Message.id.desc()).first()

    @staticmethod
    def insert_into_database(message):
        with Session(Database.instance().engine) as session:
            session.add(message)
            session.commit()


class Database():
    _instance = None

    def __init__(self, app):
        assert Database._instance is None, "Cannot instantiate database twice!"

        self.engine = create_engine(app.config["DATABASE_URI"])
        Base.metadata.create_all(self.engine)

        Database._instance = self
        self._seed_data()

    def _seed_data(self):
        flag = None
        with open(os.path.abspath(os.curdir) + '/flag.txt', 'r') as f:
            flag = f.read().strip()

        with Session(self.instance().engine) as session:
            users = [
                User(username='admin', password=generate_password_hash(
                    ADMIN_PASS), email=f'{flag}@infosec-web.at'),
            ]
            session.add_all(users)
            session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
