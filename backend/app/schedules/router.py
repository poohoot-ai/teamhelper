"""일정·캘린더 API (API-070~074, 089)."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.core.db import SessionDep
from app.core.errors import error_responses
from app.core.schemas import CursorDep, Page
from app.core.security import OwnedPet
from app.core.stub import example
from app.schedules import service
from app.schedules.examples import CALENDAR, SCHEDULE, SCHEDULES, UPDATED_OCCURRENCE
from app.schedules.schemas import (
    Calendar,
    Occurrence,
    OccurrenceUpdate,
    Schedule,
    ScheduleUpdate,
)

router = APIRouter(prefix="/api/v1/pets/{pet_id}", tags=["schedules"])


@router.get(
    "/calendar",
    response_model=Calendar,
    summary="월 캘린더 조회 (API-070)",
    responses={200: example(CALENDAR), **error_responses(access="OWNER")},
)
def read_calendar(
    pet: OwnedPet,
    session: SessionDep,
    month: Annotated[
        str, Query(pattern=r"^(19|20|21)\d{2}-(0[1-9]|1[0-2])$", description="YYYY-MM")
    ],
) -> Calendar:
    return service.read_calendar(session, pet, month)


@router.get(
    "/schedules",
    response_model=Page[Schedule],
    summary="일정 목록 조회 (API-089)",
    responses={200: example(SCHEDULES), **error_responses(access="OWNER")},
)
def list_schedules(
    pet: OwnedPet,
    page: CursorDep,
    session: SessionDep,
    kind: Annotated[
        Literal["single", "recurring"] | None, Query(description="한 번 또는 반복 일정만")
    ] = None,
) -> Page[Schedule]:
    return service.list_schedules(session, pet, kind, page)


@router.patch(
    "/occurrences/{occurrence_id}",
    response_model=Occurrence,
    summary="일정 회차 수정 (API-071)",
    responses={
        200: example(UPDATED_OCCURRENCE),
        **error_responses("invalid_status", access="OWNER", writes=True),
    },
)
def update_occurrence(
    pet: OwnedPet, occurrence_id: uuid.UUID, body: OccurrenceUpdate, session: SessionDep
) -> Occurrence:
    return service.update_occurrence(session, pet, occurrence_id, body)


@router.delete(
    "/occurrences/{occurrence_id}",
    status_code=204,
    summary="일정 회차 삭제 (API-072)",
    responses=error_responses(access="OWNER", writes=True),
)
def delete_occurrence(pet: OwnedPet, occurrence_id: uuid.UUID, session: SessionDep) -> None:
    service.delete_occurrence(session, pet, occurrence_id)


@router.patch(
    "/schedules/{schedule_id}",
    response_model=Schedule,
    summary="일정 전체 수정 (API-073)",
    responses={200: example(SCHEDULE), **error_responses(access="OWNER", writes=True)},
)
def update_schedule(
    pet: OwnedPet, schedule_id: uuid.UUID, body: ScheduleUpdate, session: SessionDep
) -> Schedule:
    return service.update_schedule(session, pet, schedule_id, body)


@router.delete(
    "/schedules/{schedule_id}",
    status_code=204,
    summary="일정 전체 삭제 (API-074)",
    responses=error_responses(access="OWNER", writes=True),
)
def delete_schedule(pet: OwnedPet, schedule_id: uuid.UUID, session: SessionDep) -> None:
    service.delete_schedule(session, pet, schedule_id)
