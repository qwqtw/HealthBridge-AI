import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import monotonic
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.database import connect_engine, ready
from app.workspace import router

logger = logging.getLogger("healthbridge.requests")
logger.setLevel(logging.INFO)
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.propagate = False


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HB_", hide_input_in_errors=True)
    env: Literal["development", "test", "production"]


class Status(BaseModel):
    status: Literal["ok"] = "ok"


class Error(BaseModel):
    code: str
    request_id: str


def error(request: Request, status: int, code: str) -> JSONResponse:
    body = Error(code=code, request_id=request.state.request_id)
    return JSONResponse(body.model_dump(), status_code=status)


def create_app() -> FastAPI:
    config = Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = connect_engine("runtime")
        app.state.engine = engine
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="HealthBridge AI",
        version="0.1.0",
        lifespan=lifespan,
        openapi_url=None if config.env == "production" else "/openapi.json",
        redoc_url=None,
    )

    app.state.environment = config.env
    app.include_router(router)

    @app.middleware("http")
    async def observe(request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = monotonic()
        request.state.request_id = uuid4().hex
        try:
            if (
                config.env == "production"
                and request.url.scheme != "https"
                and request.url.path.startswith("/api/")
            ):
                response: Response = error(request, 403, "https_required")
            else:
                response = await call_next(request)
        except Exception:
            response = error(request, 500, "internal_error")
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request.state.request_id,
                    "route": getattr(request.scope.get("route"), "path", "unmatched"),
                    "status": response.status_code,
                    "elapsed_ms": round((monotonic() - start) * 1000, 2),
                }
            )
        )
        return response

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return error(request, 503, "unavailable")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        result = error(
            request,
            exc.status_code,
            {
                401: "authentication_required",
                403: "forbidden",
                429: "try_later",
                404: "not_found",
                405: "method_not_allowed",
                503: "unavailable",
            }.get(exc.status_code, "request_error"),
        )
        if exc.headers:
            result.headers.update(exc.headers)
        return result

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error(request, 422, "invalid_input")

    @app.get("/health/live")
    def live() -> Status:
        return Status()

    @app.get("/health/ready", responses={503: {"model": Error}})
    def readiness(request: Request) -> Status:
        engine: Engine = request.app.state.engine
        if not ready(engine):
            raise HTTPException(503)
        return Status()

    return app
