"""활동 API (API-028~031)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.activities import records
from app.activities.examples import ACTIVITIES, ACTIVITY, UPDATED_ACTIVITY
from app.activities.schemas import Activity, ActivityUpdate
from app.core.db import SessionDep
from app.core.errors import error_responses
from app.core.schemas import ActivityType, CursorDep, DateRangeDep, Page
from app.core.security import OwnedPet
from app.core.stub import example

router = APIRouter(prefix="/api/v1/pets/{pet_id}/activities", tags=["activities"])


@router.get(
    "",
    response_model=Page[Activity],
    summary="활동 목록 조회 (API-028)",
    responses={200: example(ACTIVITIES), **error_responses(access="OWNER")},
)
def list_activities(
    pet: OwnedPet,
    period: DateRangeDep,
    page: CursorDep,
    session: SessionDep,
    activity_type: Annotated[ActivityType | None, Query(description="활동 유형")] = None,
) -> Page[Activity]:
    return records.list_activities(session, pet, period, page, activity_type)


@router.get(
    "/{activity_id}",
    response_model=Activity,
    summary="활동 상세 조회 (API-029)",
    responses={200: example(ACTIVITY), **error_responses(access="OWNER")},
)
def read_activity(pet: OwnedPet, activity_id: uuid.UUID, session: SessionDep) -> Activity:
    return records.read_activity(session, pet, activity_id)


@router.patch(
    "/{activity_id}",
    response_model=Activity,
    summary="활동 수정 (API-030)",
    responses={200: example(UPDATED_ACTIVITY), **error_responses(access="OWNER", writes=True)},
)
def update_activity(
    pet: OwnedPet, activity_id: uuid.UUID, body: ActivityUpdate, session: SessionDep
) -> Activity:
    return records.update_activity(session, pet, activity_id, body)


@router.delete(
    "/{activity_id}",
    status_code=204,
    summary="활동 삭제 (API-031)",
    responses=error_responses(access="OWNER", writes=True),
)
def delete_activity(pet: OwnedPet, activity_id: uuid.UUID, session: SessionDep) -> None:
    records.delete_activity(session, pet, activity_id)
