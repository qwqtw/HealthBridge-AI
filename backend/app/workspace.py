from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import text

from app.auth import authorized
from app.auth import router as authentication

router = APIRouter(prefix="/api/v1")
router.include_router(authentication)


class Measurement(BaseModel):
    id: UUID
    system: str
    code: str
    label: str
    category: str
    value: Decimal
    unit: str
    unit_system: str
    observed_at: datetime
    period_start: datetime | None
    source_system: str
    source_record_id: str
    provenance: dict[str, str]
    status: str
    created_at: datetime
    updated_at: datetime


class Page(BaseModel):
    items: list[Measurement]
    more: bool


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=10, ge=1, le=50)
    category: Literal["laboratory", "vital-signs", "wearable"] | None = None
    code: str | None = Field(None, min_length=1, max_length=64)
    before: AwareDatetime | None = None
    before_id: UUID | None = None


# All identifiers in these statements are fixed by application code.
BASE = """SELECT * FROM app.measurement WHERE owner_id=:actor AND workspace_id=:workspace
    AND subject_id=:subject AND status='final'"""


@router.get("/measurements")
def measurements(request: Request, filters: Annotated[Filters, Query()]) -> Page:
    if (filters.before is None) != (filters.before_id is None):
        raise HTTPException(422)
    with authorized(request, "list") as (db, actor):
        sql = BASE
        if filters.category:
            sql += " AND category=:category"
        if filters.code:
            sql += " AND code=:code"
        if filters.before:
            sql += " AND (observed_at,id)<(:before,:before_id)"
        sql += " ORDER BY observed_at DESC,id DESC LIMIT :count"
        rows = (
            db.execute(
                text(sql),
                {
                    **filters.model_dump(),
                    "actor": actor.id,
                    "workspace": actor.workspace_id,
                    "subject": actor.subject_id,
                    "count": filters.limit + 1,
                },
            )
            .mappings()
            .all()
        )
        return Page(
            items=[Measurement.model_validate(row) for row in rows[: filters.limit]],
            more=len(rows) > filters.limit,
        )


@router.get("/measurements/{record_id}")
def measurement(request: Request, record_id: UUID) -> Measurement:
    with authorized(request, "detail", record_id) as (db, actor):
        row = (
            db.execute(
                text(BASE + " AND id=:record_id"),
                {
                    "actor": actor.id,
                    "workspace": actor.workspace_id,
                    "subject": actor.subject_id,
                    "record_id": record_id,
                },
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise HTTPException(404)
        return Measurement.model_validate(row)
