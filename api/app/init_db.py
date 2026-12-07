from app.database import engine, open_database_session
from app.models import Base
from app.seeds.seed_admin import insert_admin_user
from app.seeds.seed_branches import insert_starter_branches
from app.seeds.seed_stock import insert_starter_stock


def create_tables():
    Base.metadata.create_all(engine)


def insert_starter_data():
    with open_database_session() as session:
        insert_starter_branches(session)
        insert_admin_user(session)
        insert_starter_stock(session)
        session.commit()
