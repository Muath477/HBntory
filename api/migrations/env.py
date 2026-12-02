from alembic import context

from app.database import engine
from app.models import Base


def apply_migrations_to_database():
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()


apply_migrations_to_database()
