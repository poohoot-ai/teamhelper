"""DB 행을 응답 모델로 바꾼다."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.core.schemas import Ref
from app.feed import schemas
from app.feed.models import FeedPost, FeedPostTag, Photo


def photo_view(photo: Photo) -> schemas.Photo:
    url = f"/api/v1/pets/{photo.pet_id}/photos/{photo.id}/image"
    return schemas.Photo(
        id=photo.id,
        post_id=photo.post_id,
        position=photo.position,
        image_url=url,
        thumbnail_url=f"{url}?size=thumbnail",
        width=photo.width,
        height=photo.height,
        comment=photo.comment,
        taken_on=photo.taken_on,
        taken_source=photo.taken_source,
        posted_at=photo.posted_at,
        review_status=photo.review_status,
        review_reason=photo.review_reason,
    )


def post_views(session: Session, posts: Sequence[FeedPost]) -> list[schemas.FeedPost]:
    """게시물마다 따로 조회하지 않고 사진, 태그, 활동을 한 번에 가져온다."""
    ids = [post.id for post in posts]
    photos: dict[uuid.UUID, list[schemas.Photo]] = {}
    for photo in session.scalars(
        select(Photo).where(Photo.post_id.in_(ids)).order_by(Photo.post_id, Photo.position)
    ):
        photos.setdefault(photo.post_id, []).append(photo_view(photo))
    tags: dict[uuid.UUID, list[str]] = {}
    for post_id, tag in session.execute(
        select(FeedPostTag.post_id, FeedPostTag.tag)
        .where(FeedPostTag.post_id.in_(ids))
        .order_by(FeedPostTag.created_at, FeedPostTag.tag)
    ):
        tags.setdefault(post_id, []).append(tag)
    activity_ids = [post.activity_id for post in posts if post.activity_id]
    activities = {
        row.id: Ref(type="activity", id=row.id, date=row.occurred_on)
        for row in session.execute(
            select(Activity.id, Activity.occurred_on).where(Activity.id.in_(activity_ids))
        )
    }
    return [
        schemas.FeedPost(
            id=post.id,
            content=post.content,
            photos=photos.get(post.id, []),
            tags=tags.get(post.id, []),
            activity_date=post.activity_date,
            activity_date_source=post.activity_date_source,
            posted_at=post.posted_at,
            activity=activities.get(post.activity_id) if post.activity_id else None,
        )
        for post in posts
    ]
