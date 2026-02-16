from flask_login import UserMixin
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

Base = declarative_base()


class User(UserMixin, Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    firstname = Column(String(64), nullable=False)
    lastname = Column(String(64), nullable=False)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)

    def __init__(self, firstname=None, lastname=None, username=None, password=None):
        self.firstname = firstname
        self.lastname = lastname
        self.username = username
        self.password = password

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
            session.add(user)
            session.commit()

    @staticmethod
    def get_user_by_id(uid):
        with Session(Database.instance().engine) as session:
            return session.query(User).filter_by(id=uid).first()


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), nullable=False, unique=True)
    number = Column(String(64), nullable=False)
    guests = Column(String(64), nullable=False)
    date = Column(String(64), nullable=False)
    destination = Column(String(64), nullable=False)

    def __init__(self, name=None, number=None, guests=None, date=None, destination=None):
        self.name = name
        self.number = number
        self.guests = guests
        self.date = date
        self.destination = destination

    @staticmethod
    def insert_into_database(reservation):
        with Session(Database.instance().engine) as session:
            session.add(reservation)
            session.commit()


class Database():
    _instance = None

    def __init__(self, app):
        assert Database._instance is None, "Cannot instantiate database twice!"

        self.engine = create_engine(app.config["DATABASE_URI"])
        Base.metadata.create_all(self.engine)

        Database._instance = self

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
