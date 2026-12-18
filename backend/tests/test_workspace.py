"""T02. Run only in the disposable project via scripts/verify.py."""

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from app.auth import Actor, digest, scope
from app.database import connect_engine
from app.main import create_app, logger

pytestmark = pytest.mark.skipif(
    os.getenv("HB_INTEGRATION") != "1", reason="requires disposable T02 database"
)
BASE = "/api/v1"
RECORDS = BASE + "/measurements"
ORIGIN = "http://testserver"


@pytest.fixture
def client() -> Iterator[TestClient]:
    assert os.environ["HB_ENV"] == "test"
    with TestClient(create_app()) as browser:
        yield browser


def login(browser: TestClient, name: str, origin: str = ORIGIN) -> Actor:
    challenge = browser.get(BASE + "/auth/challenge").json()["token"]
    res = browser.post(
        BASE + "/auth/login",
        headers={"Origin": origin, "X-CSRF-Token": challenge},
        json={"username": name, "password": (Path("/run/secrets") / name).read_text()},
    )
    assert res.status_code == 204
    assert (
        "HttpOnly" in res.headers["set-cookie"]
        and "SameSite=strict" in res.headers["set-cookie"]
    )
    return Actor.model_validate(browser.get(BASE + "/me").json())


def test_authentication_and_revocation(client: TestClient) -> None:
    assert client.get(BASE + "/me").status_code == 401
    assert client.get(RECORDS).status_code == 401
    client.cookies.set("hb_local", "forged")
    assert client.get(RECORDS).status_code == 401
    client.cookies.clear()
    payload = {"username": "avery", "password": "private-sentinel"}
    challenge = client.get(BASE + "/auth/challenge").json()["token"]
    with patch.object(logger, "info") as log:
        assert client.post(BASE + "/auth/login", json=payload).status_code == 403
        headers = {"Origin": ORIGIN, "X-CSRF-Token": challenge}
        assert (
            client.post(BASE + "/auth/login", json=payload, headers=headers).status_code
            == 401
        )
        assert (
            client.post(
                BASE + "/auth/login",
                json={**payload, "username": "unknown"},
                headers=headers,
            ).status_code
            == 401
        )
        actor = login(client, "avery")
        token = client.cookies["hb_local"]
        assert client.post(BASE + "/auth/logout").status_code == 403
        headers["X-CSRF-Token"] = actor.csrf
        assert (
            client.post(
                BASE + "/auth/logout",
                headers={**headers, "Origin": "https://wrong.invalid"},
            ).status_code
            == 403
        )
        assert client.get(BASE + "/me").status_code == 200
        assert client.post(BASE + "/auth/logout", headers=headers).status_code == 204
        assert "hb_local" not in client.cookies
        client.cookies.set("hb_local", token)
        assert client.get(BASE + "/me").status_code == 401
        for sensitive in ("private-sentinel", "avery", token, actor.csrf):
            assert sensitive not in str(log.call_args_list)


def test_expiration_and_rotation(client: TestClient) -> None:
    login(client, "avery")
    old = client.cookies["hb_local"]
    with patch("app.auth.MAX_AGE", -1):
        with patch("app.auth.digest", wraps=digest) as spy:
            nonce = client.get(BASE + "/auth/challenge").json()["token"]
            res = client.post(
                BASE + "/auth/login",
                headers={"Origin": ORIGIN, "X-CSRF-Token": nonce},
                json={
                    "username": "avery",
                    "password": Path("/run/secrets/avery").read_text(),
                },
            )
            assert res.status_code == 204
            expired = spy.call_args.args[0]
    assert expired != old
    for invalid in [old, expired]:
        client.cookies.clear()
        client.cookies.set("hb_local", invalid)
        assert client.get(RECORDS).status_code == 401


def test_https_policy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HB_ENV", "production")
    monkeypatch.setenv("HB_ORIGIN", "https://example.test")
    with TestClient(create_app(), base_url="https://example.test") as browser:
        login(browser, "avery", "https://example.test")
        assert "__Host-hb" in browser.cookies
        assert all(c.secure for c in browser.cookies.jar)
        assert browser.get("/docs").status_code == 404


def test_two_owners_and_concurrent_reads(client: TestClient) -> None:
    with TestClient(create_app()) as other:
        a, b = login(client, "avery"), login(other, "jordan")
        assert a.workspace_id != b.workspace_id and a.subject_id != b.subject_id

        def read(browser: TestClient) -> set[str]:
            result = browser.get(RECORDS + "?limit=50")
            assert result.status_code == 200
            return {row["id"] for row in result.json()["items"]}

        first, second = read(client), read(other)
        assert len(first) == len(second) == 30 and not first & second
        # Deliberately give RLS the other owner's valid scope, keeping the
        # authenticated actor unchanged. The application predicates must
        # still exclude every foreign row, including a known detail ID.
        with patch("app.auth.scope", side_effect=lambda db, _: scope(db, b)):
            assert read(client) == set()
            assert client.get(RECORDS + "/" + next(iter(second))).status_code == 404
        for browser, foreign, actor in [(client, second, b), (other, first, a)]:
            target = next(iter(foreign))
            assert (
                browser.get(
                    RECORDS + "/" + target,
                    headers={
                        "X-User-ID": str(actor.id),
                        "X-Workspace-ID": str(actor.workspace_id),
                    },
                ).status_code
                == 404
            )
            assert (
                browser.get(RECORDS + "?owner_id=" + str(actor.id)).status_code == 422
            )
            assert (
                browser.get(
                    RECORDS + "?subject_id=" + str(actor.subject_id)
                ).status_code
                == 422
            )
        with ThreadPoolExecutor(max_workers=4) as pool:
            assert list(pool.map(read, [client, other] * 6)) == [first, second] * 6


def test_login_rate_limit(client: TestClient) -> None:
    token = client.get(BASE + "/auth/challenge").json()["token"]
    statuses = [
        client.post(
            BASE + "/auth/login",
            headers={"Origin": ORIGIN, "X-CSRF-Token": token},
            json={"username": "unknown", "password": "invalid"},
        ).status_code
        for _ in range(9)
    ]
    assert statuses[-1] == 429
    login(client, "jordan")


def test_pages_filters_and_provenance(client: TestClient) -> None:
    login(client, "avery")
    for invalid in [
        "before=2026-12-01T01:00:00Z",
        "limit=51",
        "limit=0",
        "category=other",
        "before=2026-11-02",
    ]:
        assert client.get(RECORDS + "?" + invalid).status_code == 422
    page = client.get(RECORDS + "?limit=4&category=laboratory").json()
    assert page["more"] and len(page["items"]) == 4
    sample = page["items"][-1]
    tail = client.get(
        RECORDS,
        params={
            "code": "718-7",
            "before": sample["observed_at"],
            "before_id": sample["id"],
        },
    ).json()
    assert len(tail["items"]) == 2 and not tail["more"]
    assert {i["id"] for i in tail["items"]}.isdisjoint(i["id"] for i in page["items"])
    detail = client.get(RECORDS + "/" + sample["id"]).json()
    assert sample == detail
    assert detail["source_system"] == "Harbor Lab" and detail["unit"] == "g/L"
    assert detail["provenance"] == {
        "method": "Blood specimen · photometry",
        "fixture": "Synthetic observation series",
        "version": "1.0",
    }
    assert client.get(RECORDS + "?code=absent").json() == {"items": [], "more": False}


def test_same_connection_commit_and_rollback(client: TestClient) -> None:
    a, b = login(client, "avery"), login(client, "jordan")
    engine = create_engine(connect_engine("runtime").url, pool_size=1, max_overflow=0)
    count = text("SELECT count(*) FROM app.measurement")
    with engine.begin() as db:
        pid = db.scalar(text("SELECT pg_backend_pid()"))
        assert db.scalar(text("SELECT current_user")) == "runtime"
        assert db.scalar(count) == 0
        scope(db, a)
        assert db.scalar(count) == 30
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.measurement WHERE owner_id=:id"),
                {"id": b.id},
            )
            == 0
        )
    with engine.connect() as db:
        assert (
            db.scalar(text("SELECT pg_backend_pid()")) == pid and db.scalar(count) == 0
        )
        scope(db, b)
        assert db.scalar(count) == 30
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.measurement WHERE owner_id=:id"),
                {"id": a.id},
            )
            == 0
        )
        db.rollback()
    with engine.begin() as db:
        assert (
            db.scalar(text("SELECT pg_backend_pid()")) == pid and db.scalar(count) == 0
        )
        scope(db, a.model_copy(update={"workspace_id": b.workspace_id}))
        assert db.scalar(count) == 0
    for statement in [
        "INSERT INTO app.measurement DEFAULT VALUES",
        "DELETE FROM app.audit",
        "SELECT * FROM app.audit",
        "UPDATE app.measurement SET value=1",
    ]:
        with pytest.raises(ProgrammingError) as exc, engine.begin() as db:
            db.execute(text(statement))
        assert getattr(exc.value.orig, "sqlstate", None) == "42501"
    engine.dispose()
