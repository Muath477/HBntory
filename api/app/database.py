import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
DatabaseSession = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def open_database_session():
    with DatabaseSession() as session:
        yield session
