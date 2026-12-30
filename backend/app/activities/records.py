"""활동 조회·수정·삭제 (API-028~031)."""

import uuid
from collections.abc import Sequence
from datetime import date

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app.activities import schemas
from app.activities.models import Activity
from app.core.errors import ApiError
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import ActivityType, CursorQuery, DateRangeQuery, Page, Ref
from app.feed.models import FeedPost
from app.pets.models import Pet


def activity_views(session: Session, rows: Sequence[Activity]) -> list[schemas.Activity]:
    """활동마다 따로 조회하지 않고 연결된 게시물을 한 번에 가져온다."""
    posts: dict[uuid.UUID, list[Ref]] = {}
    for post_id, activity_id, day in session.execute(
        select(FeedPost.id, FeedPost.activity_id, FeedPost.activity_date)
        .where(FeedPost.activity_id.in_([row.id for row in rows]))
        .order_by(FeedPost.id)
    ):
        posts.setdefault(activity_id, []).append(Ref(type="feed_post", id=post_id, date=day))
    return [
        schemas.Activity(
            id=row.id,
            activity_type=row.activity_type,
            title=row.title,
            description=row.description,
            occurred_on=row.occurred_on,
            date_source=row.date_source,
            time_of_day=row.time_of_day,
            occurred_time=row.occurred_time,
            posted_at=row.posted_at,
            input_source=row.input_source,
            feed_posts=posts.get(row.id, []),
        )
        for row in rows
    ]


def list_activities(
    session: Session,
    pet: Pet,
    period: DateRangeQuery,
    page: CursorQuery,
    activity_type: ActivityType | None = None,
) -> Page[schemas.Activity]:
    """활동일 최신순. 날짜가 같으면 나중에 저장한 활동이 먼저 온다(ID가 시간순이다)."""
    query = select(Activity).where(Activity.pet_id == pet.id)
    if period.date_from:
        query = query.where(Activity.occurred_on >= period.date_from)
    if period.date_to:
        query = query.where(Activity.occurred_on <= period.date_to)
    if activity_type:
        query = query.where(Activity.activity_type == activity_type)
    if page.cursor:
        position = decode_cursor(page.cursor, date.fromisoformat)
        query = query.where(tuple_(Activity.occurred_on, Activity.id) < position)
    rows = session.scalars(
        query.order_by(Activity.occurred_on.desc(), Activity.id.desc()).limit(page.limit + 1)
    ).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    return Page[schemas.Activity](
        items=activity_views(session, shown),
        next_cursor=encode_cursor(shown[-1].occurred_on.isoformat(), shown[-1].id)
        if has_more
        else None,
    )


def _owned_activity(
    session: Session, pet: Pet, activity_id: uuid.UUID, *, lock: bool = False
) -> Activity:
    query = select(Activity).where(Activity.id == activity_id, Activity.pet_id == pet.id)
    row = session.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise ApiError("not_found")
    return row


def read_activity(session: Session, pet: Pet, activity_id: uuid.UUID) -> schemas.Activity:
    return activity_views(session, [_owned_activity(session, pet, activity_id)])[0]


def update_activity(
    session: Session, pet: Pet, activity_id: uuid.UUID, body: schemas.ActivityUpdate
) -> schemas.Activity:
    """보낸 필드만 바꾼다. 연결된 게시물의 날짜와 글은 바꾸지 않는다."""
    row = _owned_activity(session, pet, activity_id, lock=True)
    changes = body.model_dump(exclude_unset=True)
    if "description" in changes:
        changes["description"] = changes["description"] or None
    if changes.get("occurred_on", row.occurred_on) != row.occurred_on:
        row.date_source = "user"
    for field, value in changes.items():
        setattr(row, field, value)
    session.commit()
    return activity_views(session, [row])[0]


def delete_activity(session: Session, pet: Pet, activity_id: uuid.UUID) -> None:
    """게시물, 진료 기록, 완료한 일정은 남고 연결만 풀린다(FK SET NULL)."""
    session.delete(_owned_activity(session, pet, activity_id, lock=True))
    session.commit()
