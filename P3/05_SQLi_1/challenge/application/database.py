from sqlalchemy import create_engine, text, Column, Integer, Float, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

Base = declarative_base()


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), nullable=False, unique=True)
    professor = Column(Text(), nullable=False)
    content = Column(Text(), nullable=False)
    price = Column(Float(2), nullable=False)

    def __init__(self, name=None, professor=None, content=None, price=None):
        self.name = name
        self.professor = professor
        self.content = content
        self.price = price

    @staticmethod
    def get_all(search=None):
        with Session(Database.instance().engine) as session:
            if search:
                return session.query(Exam).filter(text(f"name = '{search}'"))
            else:
                return session.query(Exam).all()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)

    def __init__(self, username=None, password=None):
        self.username = username
        self.password = password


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
                Exam("InfoSec P3 Questions", "M. Eichlseder", "Redacted...", 1337.3),
                Exam("Operating Systems 2023", "D. Gruss", "Redacted...", 4096.0),
                Exam("Analysis T1 2021", "P. Grabner", "Redacted...", 42.0),
                Exam("Daniel's Diary", "D. Gruss", "Redacted...", 9999.0)
            ]

            with open("flag.txt", "r") as f:
                flag = f.readline().rstrip("\n")

            users = [
                User("admin", flag),
                User("daniel", "ID0ntL1k3T0Study")
            ]

            session.add_all(exams)
            session.add_all(users)
            session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
