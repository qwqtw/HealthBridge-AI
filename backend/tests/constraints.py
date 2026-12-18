"""Independent writer-negative checks restricted to the disposable database."""

import os

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import connect_engine

assert os.environ["HB_ENV"] == "test"
engine = connect_engine("migrator")
for assignment, code in [
    ("unit=''", "23514"),
    ("code=' '", "23514"),
    ("value='NaN'", "23514"),
    ("status='made-up'", "23514"),
    ("observed_at=NULL", "23502"),
    ("period_start=observed_at", "23514"),
    ("provenance='{}'", "23514"),
    ("subject_id=gen_random_uuid()", "23503"),
    ("source_record_id=''", "23514"),
    ("updated_at=created_at-interval '1 day'", "23514"),
]:
    with engine.connect() as db:
        try:
            db.execute(
                text(
                    "UPDATE app.measurement SET "
                    + assignment
                    + " WHERE id=(SELECT id FROM app.measurement LIMIT 1)"
                )
            )
        except IntegrityError as exc:
            assert getattr(exc.orig, "sqlstate", None) == code
        else:
            raise AssertionError(assignment)
        finally:
            db.rollback()
print("Ten invalid measurement writes rejected by constraints")
with engine.connect() as db:
    outcomes = set(
        db.execute(text("SELECT DISTINCT action,allowed FROM app.audit")).tuples()
    )
    assert {
        ("login", True),
        ("login", False),
        ("logout", True),
        ("logout", False),
        ("detail", False),
        ("detail", True),
        ("list", True),
        ("list", False),
    } <= outcomes
    assert (
        db.scalar(text("SELECT count(*) FROM app.audit WHERE request_id IS NULL")) == 0
    )
    assert (
        db.scalar(
            text(
                "SELECT count(*) FROM app.account WHERE password_hash LIKE '$argon2id$%'"
            )
        )
        == 2
    )
    print("Verified Argon2id and correlated audit entries for access and denials")
