"""통합 피드 조회와 게시물 조회·수정·삭제."""

import uuid
from datetime import date

from sqlalchemy import delete, func, select, tuple_
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.core.errors import ApiError, ErrorDetail
from app.core.jobs import enqueue_file_delete
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import CursorQuery, DateRangeQuery, Page
from app.feed import schemas
from app.feed.models import FeedPost, FeedPostTag, Photo
from app.feed.views import post_views
from app.health.models import MedicalVisit
from app.pets.models import Pet


def list_feed(
    session: Session, pet: Pet, period: DateRangeQuery, page: CursorQuery
) -> Page[schemas.FeedPost]:
    """활동일 최신순. 날짜가 같으면 나중에 저장한 게시물이 먼저 온다(ID가 시간순이다)."""
    query = select(FeedPost).where(FeedPost.pet_id == pet.id)
    if period.date_from:
        query = query.where(FeedPost.activity_date >= period.date_from)
    if period.date_to:
        query = query.where(FeedPost.activity_date <= period.date_to)
    if page.cursor:
        position = decode_cursor(page.cursor, date.fromisoformat)
        query = query.where(tuple_(FeedPost.activity_date, FeedPost.id) < position)
    rows = session.scalars(
        query.order_by(FeedPost.activity_date.desc(), FeedPost.id.desc()).limit(page.limit + 1)
    ).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    return Page[schemas.FeedPost](
        items=post_views(session, shown),
        next_cursor=encode_cursor(shown[-1].activity_date.isoformat(), shown[-1].id)
        if has_more
        else None,
    )


def list_months(session: Session, pet: Pet) -> list[schemas.FeedMonth]:
    """활동일 기준으로 기록이 있는 달만 최신순으로 준다."""
    month = func.to_char(FeedPost.activity_date, "YYYY-MM").label("month")
    rows = session.execute(
        select(month, func.count(FeedPost.id.distinct()), func.count(Photo.id))
        .outerjoin(Photo, Photo.post_id == FeedPost.id)
        .where(FeedPost.pet_id == pet.id)
        .group_by(month)
        .order_by(month.desc())
    )
    return [
        schemas.FeedMonth(month=name, post_count=post_count, photo_count=photo_count)
        for name, post_count, photo_count in rows
    ]


def _owned_post(session: Session, pet: Pet, post_id: uuid.UUID, *, lock: bool = False) -> FeedPost:
    query = select(FeedPost).where(FeedPost.id == post_id, FeedPost.pet_id == pet.id)
    post = session.scalar(query.with_for_update() if lock else query)
    if post is None:
        raise ApiError("not_found")
    return post


def read_post(session: Session, pet: Pet, post_id: uuid.UUID) -> schemas.FeedPost:
    return post_views(session, [_owned_post(session, pet, post_id)])[0]


def update_post(
    session: Session, pet: Pet, post_id: uuid.UUID, body: schemas.FeedPostUpdate
) -> schemas.FeedPost:
    """보낸 필드만 바꾼다. 글이나 태그를 고쳐도 활동은 바뀌지 않는다."""
    post = _owned_post(session, pet, post_id, lock=True)
    sent = body.model_fields_set

    moves = body.activity_date is not None and body.activity_date != post.activity_date
    if moves and post.activity_id and body.update_linked_activity is None:
        raise ApiError("activity_date_choice_required")

    if "content" in sent:
        content = body.content or None
        if content is None and not _has_photos(session, post):
            detail = ErrorDetail(field="content", reason="사진이 없으면 글을 비울 수 없어요.")
            raise ApiError("validation_error", details=[detail])
        post.content = content
    if moves:
        post.activity_date = body.activity_date
        post.activity_date_source = "user"
        if post.activity_id and body.update_linked_activity:
            activity = session.get_one(Activity, post.activity_id)
            activity.occurred_on = body.activity_date
            activity.date_source = "user"
    if "tags" in sent:
        _replace_tags(session, post, body.tags or [])
    session.commit()
    return post_views(session, [post])[0]


def _has_photos(session: Session, post: FeedPost) -> bool:
    return session.scalar(select(Photo.id).where(Photo.post_id == post.id).limit(1)) is not None


def _replace_tags(session: Session, post: FeedPost, tags: list[str]) -> None:
    current = set(session.scalars(select(FeedPostTag.tag).where(FeedPostTag.post_id == post.id)))
    session.execute(
        delete(FeedPostTag).where(FeedPostTag.post_id == post.id, FeedPostTag.tag.not_in(tags))
    )
    session.add_all(
        FeedPostTag(post_id=post.id, tag=tag, origin="manual") for tag in tags if tag not in current
    )


def delete_post(
    session: Session, pet: Pet, post_id: uuid.UUID, delete_activity: bool | None
) -> None:
    post = _owned_post(session, pet, post_id, lock=True)
    activity_id = post.activity_id
    if activity_id and delete_activity is None:
        raise ApiError("activity_delete_choice_required")

    files = session.execute(
        select(Photo.storage_key, Photo.thumbnail_key).where(Photo.post_id == post.id)
    ).all()
    enqueue_file_delete(session, [key for row in files for key in row], post.user_id)
    session.delete(post)
    session.flush()
    if activity_id and delete_activity:
        # 두 게시물을 동시에 지울 때 서로를 보고 활동을 남기지 않도록 활동을 잠근다.
        activity = session.get(Activity, activity_id, with_for_update=True)
        if activity and not _is_still_used(session, activity_id):
            session.delete(activity)
    session.commit()


def _is_still_used(session: Session, activity_id: uuid.UUID) -> bool:
    """다른 게시물이나 진료 기록이 같은 활동을 쓰면 활동을 남긴다."""
    return any(
        session.scalar(select(model.id).where(model.activity_id == activity_id).limit(1))
        for model in (FeedPost, MedicalVisit)
    )


def link_activity(
    session: Session, pet: Pet, post_id: uuid.UUID, activity_id: uuid.UUID
) -> schemas.FeedPost:
    """활동 횟수는 늘지 않고, 게시물의 활동일도 그대로 둔다."""
    post = _owned_post(session, pet, post_id, lock=True)
    found = session.scalar(  # 연결하는 동안 활동이 지워지지 않게 잠근다.
        select(Activity.id)
        .where(Activity.id == activity_id, Activity.pet_id == pet.id)
        .with_for_update(read=True)
    )
    if found is None:
        raise ApiError("not_found")
    post.activity_id = found
    session.commit()
    return post_views(session, [post])[0]


def unlink_activity(session: Session, pet: Pet, post_id: uuid.UUID) -> None:
    """게시물과 활동은 모두 남는다."""
    _owned_post(session, pet, post_id, lock=True).activity_id = None
    session.commit()


def photo_file_key(session: Session, pet: Pet, photo_id: uuid.UUID, *, thumbnail: bool) -> str:
    photo = session.scalar(select(Photo).where(Photo.id == photo_id, Photo.pet_id == pet.id))
    if photo is None:
        raise ApiError("not_found")
    return photo.thumbnail_key if thumbnail else photo.storage_key
