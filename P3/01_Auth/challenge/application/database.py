from os import urandom
from random import randint

from datetime import datetime
from flask_login import UserMixin
from sqlalchemy import create_engine, desc, Column, Integer, Float, String, DateTime, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship
from werkzeug.security import generate_password_hash

Base = declarative_base()


class User(UserMixin, Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True)
    password = Column(String(128), nullable=False)
    role = Column(String(64), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)

    group = relationship("Group", back_populates="users", lazy="joined")

    def __init__(self, username=None, password=None, role="student", group=None):
        self.username = username
        self.password = generate_password_hash(password, method="scrypt")
        self.role = role

        if group is None:
            self.group = Group(name=f"infosec2025g{randint(100, 999)}")
        else:
            self.group = group

    @property
    def latest_test_run(self):
        with Session(Database.instance().engine) as session:
            return session.query(TestRun).filter_by(group_id=self.group_id).order_by(desc(TestRun.timestamp)).first()

    @staticmethod
    def get_all(username=None):
        with Session(Database.instance().engine) as session:
            if username:
                return session.query(User).filter_by(username=username).first()
            else:
                return session.query(User).all()

    @staticmethod
    def get_by_id(uid):
        with Session(Database.instance().engine) as session:
            return session.query(User).filter_by(id=uid).first()

    @staticmethod
    def insert(user):
        with Session(Database.instance().engine) as session:
            session.add(user)
            session.commit()


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), nullable=False)
    commit = Column(String(64), nullable=False)
    tag =  Column(String(64), nullable=True)

    users = relationship("User", back_populates="group", lazy="joined", cascade="all, delete-orphan")
    test_runs = relationship("TestRun", back_populates="group", lazy="joined")

    def __init__(self, id=None, name=None):
        self.id = id
        self.name = name
        self.commit = urandom(5).hex()
        self.tag = None

    @property
    def latest_test_run(self):
        with Session(Database.instance().engine) as session:
            return session.query(TestRun).filter_by(group_id=self.id).order_by(desc(TestRun.timestamp)).first()

    @staticmethod
    def get_all():
        with Session(Database.instance().engine) as session:
            return session.query(Group).all()

    @staticmethod
    def get_by_id(gid):
        with Session(Database.instance().engine) as session:
            return session.query(Group).filter_by(id=gid).first()

    @staticmethod
    def insert(group):
        with Session(Database.instance().engine) as session:
            session.add(group)
            session.commit()


class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(Integer, primary_key=True)
    flags = Column(JSON, nullable=True)
    score = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.now(), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)

    group = relationship("Group", back_populates="test_runs", lazy="joined")

    def __init__(self, flags={}, score=0.0, group=None):
        self.flags = flags
        self.score = score
        self.timestamp = datetime.now()
        self.group = group

    @staticmethod
    def get_all():
        with Session(Database.instance().engine) as session:
            return session.query(TestRun).all()

    @staticmethod
    def insert(test_run):
        with Session(Database.instance().engine) as session:
            session.add(test_run)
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
        with open("flag.txt", "r") as file:
            flag = file.read().strip()

        with Session(self.instance().engine) as session:
            admin_group = Group(id=randint(2000, 2100), name="infosec2025-reference")
            admin_user = User(username="admin", password=urandom(64).hex(), role="admin", group=admin_group)
            admin_test_run = TestRun(flags={"01_Auth": flag}, score=112.5, group=admin_group)

            session.add(admin_user)
            session.add(admin_test_run)
            session.commit()

            users = [User(username=f"user{index}", password=urandom(64).hex(), role="student") for index in range(50)]

            session.add_all(users)
            session.commit()

            test_runs = [TestRun(group=group) for group in session.query(Group).filter(Group.id != admin_group.id).all()]
            session.add_all(test_runs)
            session.commit()

    @staticmethod
    def instance():
        if Database._instance is None:
            Database()

        return Database._instance
