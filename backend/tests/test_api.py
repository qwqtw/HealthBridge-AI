import json
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.database import connect_engine
from app.main import create_app, logger


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch) -> Iterator[MagicMock]:
    monkeypatch.setenv("HB_ENV", "test")
    with patch("app.main.connect_engine") as factory:
        yield factory.return_value


def test_contract(engine: MagicMock) -> None:
    conn = engine.connect.return_value.__enter__.return_value
    with TestClient(create_app()) as client:
        assert client.get("/health/live").json() == {"status": "ok"}
        engine.connect.assert_not_called()
        conn.scalar.return_value = "0002"
        assert client.get("/health/ready").status_code == 200
        conn.scalar.return_value = "stale"
        assert client.get("/health/ready").status_code == 503
        engine.connect.side_effect = SQLAlchemyError("sensitive")
        res = client.get("/health/ready")
        assert res.status_code == 503
        assert res.json() == {
            "code": "unavailable",
            "request_id": res.headers["x-request-id"],
        }
        assert client.get("/health/live").status_code == 200
        spec = client.get("/openapi.json").json()
        assert "503" in spec["paths"]["/health/ready"]["get"]["responses"]
    engine.dispose.assert_called_once()


def test_safe_errors(engine: MagicMock) -> None:
    app = create_app()

    @app.get("/validate")
    def validate(number: int) -> int:
        return number

    with TestClient(app) as client, patch.object(logger, "info") as log:
        engine.connect.side_effect = RuntimeError("sentinel")
        for res, expected in [
            (client.get("/sentinel?secret=sentinel"), 404),
            (client.post("/health/live"), 405),
            (client.get("/validate?number=sentinel"), 422),
            (client.get("/health/ready"), 500),
        ]:
            assert res.status_code == expected
            assert res.json()["request_id"] == res.headers["x-request-id"]
            assert "sentinel" not in res.text
        assert log.call_count == 4
        for call in log.call_args_list:
            assert "sentinel" not in call.args[0]
            assert json.loads(call.args[0])["event"] == "http_request"


def test_configuration(engine: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HB_ENV")
    with pytest.raises(ValidationError):
        create_app()
    monkeypatch.setenv("HB_ENV", "production")
    with TestClient(create_app()) as client:
        assert client.get("/api/v1/me").status_code == 403
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


def test_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.database.SECRETS", tmp_path)
    with pytest.raises(RuntimeError, match="unavailable"):
        connect_engine("runtime")
    secret = tmp_path / "runtime"
    secret.touch()
    with pytest.raises(RuntimeError, match="Empty"):
        connect_engine("runtime")
    secret.write_text("sentinel")
    assert "sentinel" not in str(connect_engine("runtime").url)
