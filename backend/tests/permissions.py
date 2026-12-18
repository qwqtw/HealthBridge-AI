"""Run inside the isolated Compose API after migrating."""

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.database import connect_engine, ready

engine = connect_engine("runtime")
assert ready(engine)
with engine.connect() as connection:
    assert connection.scalar(text("SELECT current_user")) == "runtime"
    assert not connection.scalar(
        text(
            "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls "
            "FROM pg_roles WHERE rolname = current_user"
        )
    )
    assert not connection.scalar(text("SELECT pg_has_role('migrator','MEMBER')"))
    for statement in (
        "CREATE SCHEMA forbidden",
        "CREATE TABLE app.forbidden(id int)",
        "CREATE TABLE public.forbidden(id int)",
        "CREATE TEMP TABLE forbidden(id int)",
        "ALTER TABLE public.alembic_version ADD COLUMN forbidden int",
        "DELETE FROM public.alembic_version",
    ):
        try:
            connection.execute(text(statement))
        except ProgrammingError as exc:
            assert getattr(exc.orig, "sqlstate", None) == "42501"
            print("Denied", statement)
        else:
            raise AssertionError(statement)
        finally:
            connection.rollback()
print("Runtime revision read and role restrictions passed")
