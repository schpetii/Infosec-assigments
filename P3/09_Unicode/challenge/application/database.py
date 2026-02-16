from os import urandom

from flask_login import UserMixin
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

Base = declarative_base()


class User(UserMixin, Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(64), nullable=False)
    name = Column(String(64), nullable=True)
    role = Column(String(64), nullable=True)
    message = Column(String(64), nullable=True)

    def __init__(self, username=None, password=None, name=None, role=None, message=None):
        self.username = username
        self.password = password
        self.name = name
        self.role = role
        self.message = message

    @staticmethod
    def get_all(username=None):
        with Session(Database.instance().engine) as session:
            if username:
                return session.query(User).filter_by(username=username).first()
            else:
                return session.query(User).all()

    @staticmethod
    def insert_into_database(user):
        with Session(Database.instance().engine) as session:
            user_tmp = session.query(User).filter_by(username=user.username).first()
            if user_tmp:
                user_tmp.username = user.username
                user_tmp.password = user.password
            else:
                session.add(user)
            session.commit()

    @staticmethod
    def get_user_by_id(uid):
        with Session(Database.instance().engine) as session:
            return session.query(User).filter_by(id=uid).first()


class Database():
    _instance = None

    def __init__(self, app):
        assert Database._instance is None, "Cannot instantiate database twice!"

        self.engine = create_engine(app.config["DATABASE_URI"])
        Base.metadata.create_all(self.engine)

        Database._instance = self
        self._seed_data()

    def _seed_data(self):
        with Session(self.instance().engine) as session:
            with open("flag.txt", "r") as f:
                flag = f.readline().rstrip("\n")

            users = [
                User(name="Julián Núñez",
                     role="Admin",
                     username="núñez",
                     password=generate_password_hash(urandom(32).hex()),
                     message=flag),
            ]

            session.add_all(users)
            session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
