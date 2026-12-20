"""활동 통계 API (API-075)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.db import SessionDep
from app.core.errors import error_responses
from app.core.security import OwnedPet
from app.core.stub import example
from app.stats import service
from app.stats.examples import STATS
from app.stats.schemas import Period, Stats

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["stats"])


@router.get(
    "/stats",
    response_model=Stats,
    summary="활동 통계 조회 (API-075)",
    responses={200: example(STATS), **error_responses(access="OWNER")},
)
def read_stats(
    pet: OwnedPet,
    session: SessionDep,
    period: Annotated[Period, Query(description="집계 단위")],
    day: Annotated[
        date | None, Query(alias="date", description="이 날짜가 든 주나 달. 기본은 오늘")
    ] = None,
) -> Stats:
    return service.read_stats(session, pet, period, day)
