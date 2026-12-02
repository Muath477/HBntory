from alembic import command
from alembic.config import Config

from app.database import DatabaseSession
from app.seeds.seed_admin import insert_admin_user
from app.seeds.seed_branches import insert_starter_branches
from app.seeds.seed_stock import insert_starter_stock


def create_tables():
    command.upgrade(Config("alembic.ini"), "head")


def insert_starter_data():
    with DatabaseSession() as session:
        insert_starter_branches(session)
        insert_admin_user(session)
        insert_starter_stock(session)
        session.commit()
