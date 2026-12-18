"""Run T01 against a new, isolated Compose project. No external Python packages."""

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "hbcheck" + uuid.uuid4().hex[:12]
ENV = dict(os.environ, HB_ENV="test", API_PORT="0", WEB_PORT="0")


def compose(*args: str) -> str:
    result = subprocess.run(
        ["docker", "compose", "-p", PROJECT, *args],
        cwd=ROOT,
        env=ENV,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout).strip()
    if output:
        print(output, flush=True)
    return output


def db_scalar(sql: str) -> str:
    return compose(
        "exec",
        "-T",
        "db",
        "psql",
        "-U",
        "postgres",
        "-d",
        "healthbridge",
        "-At",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        sql,
    )


def get(url: str, expected: int, within: int = 10) -> bytes:
    start = time.monotonic()
    while time.monotonic() - start < within:
        try:
            try:
                response = urllib.request.urlopen(url, timeout=5)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                body = response.read()
                if response.status == expected:
                    elapsed = time.monotonic() - start
                    assert elapsed <= within
                    print(f"{url} HTTP {expected} after {elapsed:.2f}s", flush=True)
                    if "/health/" in url:
                        request_id = response.headers["X-Request-ID"]
                        assert request_id
                        assert json.loads(body) == (
                            {"status": "ok"}
                            if expected == 200
                            else {"code": "unavailable", "request_id": request_id}
                        )
                    return body
        except OSError:
            pass
        time.sleep(0.25)
    raise AssertionError(f"{url} did not return {expected} within {within}s")


def main() -> None:
    if not __debug__:
        raise SystemExit("Verification requires Python assertions")
    subprocess.run([sys.executable, "scripts/setup.py"], cwd=ROOT, check=True)
    print(f"Disposable project {PROJECT}", flush=True)
    compose("config", "--quiet")
    compose("build", "--quiet", *(["--no-cache"] if "--cold" in sys.argv else []))
    compose("up", "-d", "--wait", "db")
    exists = "SELECT to_regclass('public.alembic_version') IS NOT NULL"
    schema = "SELECT to_regnamespace('app') IS NOT NULL"
    assert db_scalar(exists) == db_scalar(schema) == "f"
    print("Empty database confirmed")

    def migrate(action: str, target: str) -> None:
        print("Alembic", action, target)
        compose("run", "--rm", "--no-deps", "migrate", "alembic", action, target)

    migrate("upgrade", "head")
    assert db_scalar(schema) == "t"
    migrate("downgrade", "base")
    assert db_scalar(schema) == "f"
    migrate("upgrade", "head")
    # Normal startup applies head again to check idempotence.
    compose("up", "-d", "--wait", "--wait-timeout", "100")
    assert db_scalar("SELECT version_num FROM public.alembic_version") == "0002"
    compose("exec", "-T", "api", "python", "--version")
    compose("exec", "-T", "web", "node", "--version")
    compose("exec", "-T", "db", "postgres", "--version")
    compose(
        "exec",
        "-T",
        "api",
        "sh",
        "-ec",
        "test -s /run/secrets/runtime && test ! -e /run/secrets/migrator "
        "&& test ! -e /run/secrets/postgres && test ! -e /run/secrets/avery && test ! -e /run/secrets/jordan",
    )
    compose("exec", "-T", "api", "python", "-m", "tests.permissions")
    compose(
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "-e",
        "HB_INTEGRATION=1",
        "-v",
        f"{ROOT / '.secrets' / 'avery'}:/run/secrets/avery:ro",
        "-v",
        f"{ROOT / '.secrets' / 'jordan'}:/run/secrets/jordan:ro",
        "api",
        "sh",
        "-ec",
        "uv audit --locked && ruff check . && ruff format --check . && mypy app tests && "
        "python -m pytest -v --cov=app --cov-fail-under=80",
    )
    compose(
        "run",
        "--rm",
        "--no-deps",
        "web",
        "sh",
        "-ec",
        "npm audit && npm run contract && npm run lint && npm run typecheck && npm test && npm run build",
    )
    compose("run", "--rm", "--no-deps", "migrate", "python", "-m", "tests.constraints")
    compose("build", "--quiet", "browser")
    compose("run", "--rm", "--no-deps", "browser")
    web = "http://" + compose("port", "web", "5173")
    api = "http://" + compose("port", "api", "8000")
    assert b"HealthBridge AI" in get(web, 200)
    assert "/health/ready" in json.loads(get(web + "/openapi.json", 200))["paths"]
    get(api + "/health/live", 200)
    get(web + "/health/ready", 200)
    get(api + "/not-a-route", 404)

    def process() -> str:
        return compose(
            "exec",
            "-T",
            "api",
            "python",
            "-c",
            "from pathlib import Path;print(Path('/proc/1/stat').read_text().split()[21])",
        )

    started = process()
    print("Stopping PostgreSQL")
    compose("stop", "db")
    get(api + "/health/ready", 503, 10)
    get(api + "/health/live", 200)
    get(web + "/health/ready", 503)
    print("Restoring PostgreSQL")
    compose("up", "-d", "--wait", "db")
    get(api + "/health/ready", 200, 60)
    get(web + "/health/ready", 200)
    assert started == process()
    print(
        "PASS T01/T02: migrations, permissions, quality, identity, isolation, browser, outage and recovery"
    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(exc.stdout or "")
        raise
    finally:
        # PROJECT is generated above and never comes from an argument or .env.
        compose("--profile", "checks", "down", "--volumes", "--rmi", "local")
