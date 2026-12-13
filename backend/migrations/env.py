from alembic import context

from backend.db import Base, Session

with Session.kw["bind"].connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
