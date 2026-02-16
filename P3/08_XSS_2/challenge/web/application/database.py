from flask_login import UserMixin
from werkzeug.security import generate_password_hash
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

Base = declarative_base()


class User(UserMixin, Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)
    email = Column(String(64), nullable=True)
    note = Column(Text(), nullable=True)
    role = Column(String(64), nullable=False)

    def __init__(self, username=None, password=None, email=None, note='', role='user'):
        self.username = username
        self.password = password
        self.email = email
        self.note = note
        self.role = role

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
    def insert_into_database(user):
        with Session(Database.instance().engine) as session:
            session.add(user)
            session.commit()

    @staticmethod
    def update(uid, email, note):
        with Session(Database.instance().engine) as session:
            session.query(User).filter_by(id=uid).update(
                {
                    User.email: email,
                    User.note: note
                }
            )
            session.commit()


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), nullable=False)
    message =  Column(Text(), nullable=False)

    def __init__(self, name=None, message=None):
        self.name = name
        self.message = message

    @staticmethod
    def get_all():
        with Session(Database.instance().engine) as session:
            return session.query(Message).all()

    @staticmethod
    def insert(message):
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
        with Session(self.instance().engine) as session:
            with open("password.txt", "r") as file:
                password = file.readline().rstrip()
                hash = generate_password_hash(password, method="scrypt")
                session.add(User("admin", hash, "admin@coint.com", "Shared admin account", "admin"))
                session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
