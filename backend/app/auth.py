"""Local credentials and transaction-bound authorization for the synthetic demo."""

import hashlib
import os
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import Connection, Engine, text

router = APIRouter()
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())
MAX_AGE = 1800
PERMISSIONS = {"owner": {"profile", "list", "detail", "logout"}}


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64, pattern="^[a-z0-9_-]+$")
    password: SecretStr = Field(min_length=1, max_length=256)


class Actor(BaseModel):
    id: UUID
    workspace_id: UUID
    subject_id: UUID
    display_name: str
    role: str
    expires_at: datetime
    csrf: str


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def audit(
    db: Connection,
    request: Request,
    action: str,
    allowed: bool,
    actor: UUID | None = None,
    resource: UUID | None = None,
) -> None:
    db.execute(
        text("""INSERT INTO app.audit(request_id,actor_id,action,allowed,resource_id)
        VALUES(:request,:actor,:action,:allowed,:resource)"""),
        {
            "request": request.state.request_id,
            "actor": actor,
            "action": action,
            "allowed": allowed,
            "resource": resource,
        },
    )


def scope(db: Connection, actor: Actor) -> None:
    db.execute(
        text("""SELECT set_config('hb.actor', :actor, true),
        set_config('hb.workspace', :space, true)"""),
        {"actor": str(actor.id), "space": str(actor.workspace_id)},
    )


def secure(request: Request) -> bool:
    return bool(
        request.app.state.environment == "production" or request.url.scheme == "https"
    )


def cookie(request: Request) -> str:
    return "__Host-hb" if secure(request) else "hb_local"


def origin_ok(request: Request) -> bool:
    origin = request.headers.get("origin", "")
    if request.app.state.environment == "production":
        return bool(
            request.url.scheme == "https"
            and origin.startswith("https://")
            and origin == os.getenv("HB_ORIGIN")
            and origin == str(request.base_url).rstrip("/")
        )
    hosts = {"localhost", "127.0.0.1", "[::1]", "::1"}
    if request.app.state.environment == "test":
        hosts.update({"testserver", "web"})
    return request.url.hostname in hosts and origin == str(request.base_url).rstrip("/")


def csrf_ok(request: Request, expected: str) -> bool:
    value = request.headers.get("x-csrf-token", "")
    return (
        origin_ok(request)
        and bool(expected)
        and value.isascii()
        and secrets.compare_digest(value, expected)
    )


@router.get("/auth/challenge")
def challenge(request: Request, response: Response) -> dict[str, str]:
    token = secrets.token_urlsafe()
    response.set_cookie(
        cookie(request) + "_challenge",
        token,
        httponly=True,
        secure=secure(request),
        samesite="strict",
        max_age=300,
    )
    return {"token": token}


def sign_in(
    db: Connection, request: Request, response: Response, credentials: Credentials
) -> int:
    if not csrf_ok(request, request.cookies.get(cookie(request) + "_challenge", "")):
        return 403
    account = (
        db.execute(
            text("""SELECT id, role, password_hash FROM app.account
        WHERE username=:user"""),
            {"user": credentials.username},
        )
        .mappings()
        .one_or_none()
    )
    # Bound the number of buckets even for random, unknown names.
    key = {"user": credentials.username if account else "*"}
    attempts = db.scalar(
        text("""INSERT INTO app.login_limit AS lim
            VALUES (:user,1,now()+interval '1 minute')
            ON CONFLICT(username) DO UPDATE SET
            attempts=CASE WHEN lim.until_at<=now() THEN 1 ELSE lim.attempts+1 END,
            until_at=CASE WHEN lim.until_at<=now() THEN now()+interval '1 minute' ELSE lim.until_at END
            RETURNING attempts"""),
        key,
    )
    if attempts > 8:
        return 429
    try:
        hasher.verify(
            account["password_hash"] if account else dummy,
            credentials.password.get_secret_value(),
        )
    except VerifyMismatchError:
        return 401
    if not account or account["role"] != "owner":
        return 401
    db.execute(text("DELETE FROM app.login_limit WHERE username=:user"), key)
    db.execute(
        text("DELETE FROM app.session WHERE digest=:old OR expires_at<=now()"),
        {"old": digest(request.cookies.get(cookie(request), ""))},
    )
    token = secrets.token_urlsafe(32)
    db.execute(
        text("""INSERT INTO app.session VALUES(:digest,:id,:csrf,:expires)"""),
        {
            "digest": digest(token),
            "id": account["id"],
            "csrf": secrets.token_urlsafe(),
            "expires": datetime.now(UTC) + timedelta(seconds=MAX_AGE),
        },
    )
    audit(db, request, "login", True, account["id"])
    response.delete_cookie(
        cookie(request) + "_challenge",
        secure=secure(request),
        httponly=True,
        samesite="strict",
    )
    response.set_cookie(
        cookie(request),
        token,
        httponly=True,
        secure=secure(request),
        samesite="strict",
        max_age=MAX_AGE,
    )
    return 204


@router.post("/auth/login", status_code=204)
def login(request: Request, response: Response, credentials: Credentials) -> None:
    engine: Engine = request.app.state.engine
    with engine.begin() as db:
        status = sign_in(db, request, response, credentials)
        if status != 204:
            audit(db, request, "login", False)
    if status != 204:
        raise HTTPException(status)


@contextmanager
def authorized(
    request: Request, action: str, resource: UUID | None = None
) -> Iterator[tuple[Connection, Actor]]:
    engine: Engine = request.app.state.engine
    denied: HTTPException | None = None
    with engine.begin() as db:
        session = digest(request.cookies.get(cookie(request), ""))
        row = (
            db.execute(
                text("""SELECT a.id,a.workspace_id,a.subject_id,a.role,a.display_name,
            s.expires_at,s.csrf FROM app.session s JOIN app.account a ON a.id=s.actor_id
            WHERE s.digest=:digest AND s.expires_at>clock_timestamp()"""),
                {"digest": session},
            )
            .mappings()
            .one_or_none()
        )
        actor = Actor.model_validate(row) if row else None
        if not actor:
            denied = HTTPException(401)
        elif action not in PERMISSIONS.get(actor.role, set()):
            denied = HTTPException(403)
        elif action == "logout" and not csrf_ok(request, actor.csrf):
            denied = HTTPException(403)
        else:
            scope(db, actor)
            try:
                yield db, actor
            except HTTPException as exc:
                denied = exc
        # Commit denials as well as successful reads. No partial data writes on denial.
        audit(
            db, request, action, denied is None, actor.id if actor else None, resource
        )
    if denied:
        raise denied


@router.get("/me")
def profile(request: Request) -> Actor:
    with authorized(request, "profile") as (_, actor):
        return actor


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    with authorized(request, "logout") as (db, actor):
        db.execute(
            text("DELETE FROM app.session WHERE digest=:digest AND actor_id=:actor"),
            {"digest": digest(request.cookies[cookie(request)]), "actor": actor.id},
        )
    response.delete_cookie(
        cookie(request), httponly=True, secure=secure(request), samesite="strict"
    )
