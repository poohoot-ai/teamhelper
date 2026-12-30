"""복약 회차를 처리하고 보호자에게 앱 안에서만 알린다."""

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core.clock import KST
from app.core.config import get_settings
from app.core.db import SessionDep, get_engine
from app.core.errors import ApiError, error_responses
from app.core.security import CurrentUser
from app.notifications.models import Notification
from app.pets.models import Pet
from app.schedules.medication import DAILY, DAY, TITLE, plan
from app.schedules.models import Schedule as S
from app.schedules.models import ScheduleOccurrence as O

PREFIX = "med-check:"
OWN = Notification.dedupe_key.startswith(PREFIX)
ACTIVE = (
    select(S, O)
    .join(O, O.schedule_id == S.id)
    .join(Pet, Pet.id == S.pet_id)
    .join(User, User.id == S.user_id)
    .where(
        S.schedule_type == "medication",
        S.title == TITLE,
        S.rrule == DAILY,
        Pet.status == "living",
        Pet.user_id == S.user_id,
        User.status == "active",
        O.status == "planned",
        O.remind_at.is_not(None),
    )
)


def deliver(session, now):
    day = now.astimezone(KST).date()
    session.execute(
        delete(Notification).where(OWN, Notification.remind_at <= now - 30 * DAY)
    )
    due = session.execute(
        ACTIVE.where(O.remind_at <= now)
        .order_by(O.remind_at)
        .limit(100)
        .with_for_update(of=[S, O], skip_locked=True)
    ).all()
    for schedule, item in due:
        if item.occurs_on < day:
            item.status = "skipped"
            next_day = (
                day
                if datetime.combine(day, schedule.start_time, KST) > now
                else day + DAY
            )
        else:
            session.add(
                Notification(
                    user_id=schedule.user_id,
                    pet_id=schedule.pet_id,
                    notification_type="schedule",
                    occurrence_id=item.id,
                    dedupe_key=f"{PREFIX}{schedule.pet_id}:{day}",
                    remind_at=item.remind_at,
                    target_date=day,
                    title="복약 확인 시간이에요",
                    body="처방받은 일정과 오늘 복약 여부를 확인해 주세요.",
                )
            )
            next_day = day + DAY
        item.remind_at = None
        plan(session, schedule, next_day)
    session.flush()


def _tick():
    with Session(get_engine()) as session, session.begin():
        deliver(session, datetime.now(KST))


async def _run():
    while True:
        try:
            await asyncio.to_thread(_tick)
        except Exception:  # noqa: BLE001 - keep the recurring worker alive
            logging.getLogger(__name__).warning("medication delivery retry")
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(_app):
    settings = get_settings()
    task = (
        asyncio.create_task(_run())
        if settings.database_url
        and settings.job_workers
        else None
    )
    try:
        yield
    finally:
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


router = APIRouter(
    prefix="/api/v1/notifications/medication",
    tags=["notifications"],
    lifespan=lifespan,
)


@router.get("", responses=error_responses(access="USER"))
def inbox(user: CurrentUser, session: SessionDep, response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    next_item = session.execute(
        ACTIVE.where(S.user_id == user.id).order_by(O.remind_at)
    ).first()
    items = session.scalars(
        select(Notification)
        .where(
            OWN,
            Notification.user_id == user.id,
            Notification.remind_at > datetime.now(KST) - 30 * DAY,
        )
        .order_by(Notification.remind_at.desc())
    )
    return {
        "next_remind_at": next_item[1].remind_at.astimezone(KST) if next_item else None,
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "body": n.body,
                "remind_at": n.remind_at.astimezone(KST),
                "read_at": n.read_at.astimezone(KST) if n.read_at else None,
            }
            for n in items
        ],
    }


def _owned(session, user, id):
    row = session.scalar(
        select(Notification)
        .where(OWN, Notification.user_id == user.id, Notification.id == id)
        .with_for_update()
    )
    if not row:
        raise ApiError("not_found")
    return row


@router.patch(
    "/{id}/read",
    status_code=204,
    responses=error_responses(access="OWNER", writes=True),
)
def read_notification(id: UUID, user: CurrentUser, session: SessionDep) -> None:
    row = _owned(session, user, id)
    row.read_at = row.read_at or datetime.now(KST)
    session.commit()


@router.delete(
    "/{id}", status_code=204, responses=error_responses(access="OWNER", writes=True)
)
def delete_notification(id: UUID, user: CurrentUser, session: SessionDep) -> None:
    session.delete(_owned(session, user, id))
    session.commit()
