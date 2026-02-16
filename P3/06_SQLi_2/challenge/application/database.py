from os import urandom
from sqlalchemy import create_engine, text, Column, Integer, Float, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

Base = declarative_base()


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), nullable=False, unique=True)
    content = Column(Text(), nullable=False)
    price = Column(Float(2), nullable=False)

    def __init__(self, name=None, content=None, price=None):
        self.name = name
        self.content = content
        self.price = price

    @staticmethod
    def get_all(search=None):
        with Session(Database.instance().engine) as session:
            if search:
                return session.query(Exam).filter_by(name=search)
            else:
                return session.query(Exam).all()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)
    token = Column(String(8), nullable=False)

    def __init__(self, username=None, password=None, token=None):
        self.username = username
        self.password = password
        self.token = token

    @staticmethod
    def check_reset_token(username, token):
        with Session(Database.instance().engine) as session:
            user = session.query(User).filter_by(
                username=username, token=token
            ).first()

            return user and user.username == username


class Subscriber(Base):
    __tablename__ = "subscribers"

    id = Column(Integer, primary_key=True)
    email = Column(String(128), nullable=False)

    def __init__(self, email=None):
        self.email = email

    @staticmethod
    def add(email):
        with Session(Database.instance().engine) as session:
            session.execute(
                text(f"INSERT INTO subscribers (email) VALUES ('{email}')")
            )

            return True  # TODO Finish the newsletter registration process.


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
            exams = [
                Exam("InfoSec P3 Questions", "Redacted...", 1337.3),
                Exam("Operating Systems 2023", "Redacted...", 4096.0),
                Exam("Analysis T1 2021", "Redacted...", 42.0),
                Exam("Daniel's Diary", "Redacted...", 9999.0)
            ]

            users = [
                User("admin", "Uncr4ck4bl3Pa$$w0rd", urandom(4).hex())
            ]

            session.add_all(exams)
            session.add_all(users)
            session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
