"""Local fictional records. Never invoked by the API or in production."""

import os
from datetime import UTC, datetime, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from argon2 import PasswordHasher
from psycopg.types.json import Jsonb
from sqlalchemy import text

from app.database import SECRETS, connect_engine

# LOINC, label, category, UCUM, source, acquisition method, samples.
SERIES = [
    (
        "8867-4",
        "Heart rate",
        "vital-signs",
        "/min",
        "Bridge Band",
        "Optical pulse sensor",
        [72, 69, 73, 70, 68, 71, 70, 74, 72, 69, 71, 68],
    ),
    (
        "41950-7",
        "Daily steps",
        "wearable",
        "{steps}",
        "Bridge Band",
        "24-hour step count",
        [5310, 6824, 6100, 7348, 5730, 6204, 7472, 8624, 7312, 8932, 7910, 8436],
    ),
    (
        "718-7",
        "Hemoglobin",
        "laboratory",
        "g/L",
        "Harbor Lab",
        "Blood specimen · photometry",
        [132, 135, 133, 138, 137, 140],
    ),
]


def identifier(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, "https://healthbridge.invalid/fixtures/v1/" + key)


def seed() -> None:
    if os.environ.get("HB_ENV") not in {"development", "test"}:
        return
    engine = connect_engine("migrator")
    with engine.begin() as db:
        for n, (username, name) in enumerate(
            [("avery", "Avery Chen"), ("jordan", "Jordan Reed")]
        ):
            identity = {
                "owner": identifier(username),
                "workspace": identifier(username + "/space"),
                "subject": identifier(username + "/subject"),
            }
            password = (SECRETS / username).read_text().strip()
            if len(password) < 24:
                raise ValueError("Invalid fixture secret")
            db.execute(
                text("""INSERT INTO app.account
                (id,workspace_id,subject_id,username,display_name,password_hash,role)
                VALUES (:owner,:workspace,:subject,:username,:name,:hash,'owner')
                ON CONFLICT(id) DO NOTHING"""),
                {
                    **identity,
                    "username": username,
                    "name": name,
                    "hash": PasswordHasher().hash(password),
                },
            )
            for code, label, category, unit, source, method, values in SERIES:
                for i, value in enumerate(values):
                    offset = len(values) - 1 - i
                    when = datetime(2026, 12, 16, 18, tzinfo=UTC) - timedelta(
                        days=offset, hours=1
                    )
                    if category == "laboratory":
                        when = datetime(2026, 12, 15, 9, tzinfo=UTC) - timedelta(
                            days=28 * offset
                        )
                    if category == "wearable":
                        when = when.replace(hour=0)
                    key = f"{username}-{code}-{i:02d}"
                    db.execute(
                        text("""INSERT INTO app.measurement
                        (id, owner_id, workspace_id, subject_id, system, code,label,category,
                         value, unit, unit_system,observed_at,period_start, source_system,
                         source_record_id, provenance, status, created_at,updated_at)
                        VALUES (:id,:owner,:workspace,:subject,'http://loinc.org',:code,
                            :label,:category,:value,:unit,'http://unitsofmeasure.org',:when,
                            :start,:source,:key,:provenance,'final',:created,:created)
                        ON CONFLICT(id) DO NOTHING"""),
                        {
                            **identity,
                            "id": identifier(key),
                            "code": code,
                            "label": label,
                            "category": category,
                            "value": value + n * (925 if category == "wearable" else 7),
                            "unit": unit,
                            "when": when,
                            "start": when - timedelta(days=1)
                            if category == "wearable"
                            else None,
                            "source": source,
                            "key": key,
                            "created": datetime(2026, 12, 17, tzinfo=UTC),
                            "provenance": Jsonb(
                                {
                                    "method": method,
                                    "fixture": "Synthetic observation series",
                                    "version": "1.0",
                                }
                            ),
                        },
                    )
    engine.dispose()


if __name__ == "__main__":
    seed()
