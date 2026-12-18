from pathlib import Path
from typing import Literal

from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

SECRETS = Path("/run/secrets")


def connect_engine(role: Literal["runtime", "migrator"]) -> Engine:
    try:
        password = (SECRETS / role).read_text().strip()
    except OSError:
        raise RuntimeError("Database secret unavailable") from None
    if not password:
        raise RuntimeError("Empty database secret")
    url = URL.create(
        "postgresql+psycopg",
        username=role,
        password=password,
        host="db",
        database="healthbridge",
    )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_timeout=2,
        hide_parameters=True,
        connect_args={"connect_timeout": 2, "options": "-c statement_timeout=3000"}
        if role == "runtime"
        else {"connect_timeout": 5},
    )


def ready(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            return bool(
                connection.scalar(
                    text("SELECT version_num FROM public.alembic_version")
                )
                == "0001"
            )
    except SQLAlchemyError:
        return False
