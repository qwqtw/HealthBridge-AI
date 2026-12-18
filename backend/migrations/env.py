from alembic import context

from app.database import connect_engine

engine = connect_engine("migrator")
with engine.connect() as connection:
    context.configure(connection=connection, version_table_schema="public")
    with context.begin_transaction():
        context.run_migrations()
