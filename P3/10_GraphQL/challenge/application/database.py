import random
import string

from flask_login import UserMixin
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

Base = declarative_base()


class User(UserMixin, Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)
    multi_factor = Column(String(3), nullable=False)

    def __init__(self, username=None, password=None, multi_factor=None):
        self.username = username
        self.password = password
        self.multi_factor = multi_factor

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


class Database():
    _instance = None

    def __init__(self, app):
        assert Database._instance is None, "Cannot instantiate database twice!"

        self.engine = create_engine(app.config["DATABASE_URI"])
        Base.metadata.create_all(self.engine)

        Database._instance = self
        self._seed_data()

    def _seed_data(self):
        password = "FranksUnguessablePassword!"
        multi_factor = ''.join(random.choices(string.ascii_uppercase[:11], k=3))
        with Session(self.instance().engine) as session:
            users = [
                User("frank", generate_password_hash(
                    password, method="sha512"), multi_factor),
            ]
            session.add_all(users)
            session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
