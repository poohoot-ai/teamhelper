"""활동 통계 API (API-075)."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.errors import error_responses
from app.core.stub import example, stub_summary
from app.stats.examples import STATS
from app.stats.schemas import Period, Stats

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["stats"])


@router.get(
    "/stats",
    response_model=Stats,
    summary=stub_summary("API-075", "활동 통계 조회"),
    responses={200: example(STATS), **error_responses(access="OWNER")},
)
def read_stats(
    pet_id: uuid.UUID,
    period: Annotated[Period, Query(description="집계 단위")],
    day: Annotated[
        date | None, Query(alias="date", description="이 날짜가 든 주나 달. 기본은 오늘")
    ] = None,
) -> Stats:
    return Stats.model_validate(STATS)
