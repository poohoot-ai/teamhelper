"""게시물에 저장된 사진의 조회·수정·삭제 (API-033, 034, 036, 037)."""

import uuid
from datetime import datetime

from sqlalchemy import select, tuple_, update
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.jobs import enqueue_file_delete
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import CursorQuery, Page
from app.feed import schemas
from app.feed.models import FeedPost, Photo
from app.feed.views import photo_view
from app.pets.models import Pet


def _read_position(text: str) -> tuple[datetime, int]:
    posted_at, batch_position = text.split("/")
    return datetime.fromisoformat(posted_at), int(batch_position)


def list_photos(session: Session, pet: Pet, page: CursorQuery) -> Page[schemas.Photo]:
    """올린 순서의 최신순. 확인하지 않은 업로드의 사진은 넣지 않는다."""
    # 함께 올린 사진은 게시 시각이 같아서 묶음 안 순서로 가른다.
    query = select(Photo).where(Photo.pet_id == pet.id, Photo.post_id.is_not(None))
    if page.cursor:
        (posted_at, batch_position), photo_id = decode_cursor(page.cursor, _read_position)
        query = query.where(
            tuple_(Photo.posted_at, Photo.batch_position, Photo.id)
            < (posted_at, batch_position, photo_id)
        )
    rows = session.scalars(
        query.order_by(Photo.posted_at.desc(), Photo.batch_position.desc(), Photo.id.desc()).limit(
            page.limit + 1
        )
    ).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    return Page[schemas.Photo](
        items=[photo_view(row) for row in shown],
        next_cursor=encode_cursor(
            f"{shown[-1].posted_at.isoformat()}/{shown[-1].batch_position}", shown[-1].id
        )
        if has_more
        else None,
    )


def _saved_photo(session: Session, pet: Pet, photo_id: uuid.UUID) -> Photo:
    """수정·삭제는 게시물에 저장된 사진만 할 수 있다. 확인 전 사진은 업로드 취소로 지운다."""
    photo = session.scalar(
        select(Photo)
        .where(Photo.id == photo_id, Photo.pet_id == pet.id, Photo.post_id.is_not(None))
        .with_for_update()
    )
    if photo is None:
        raise ApiError("not_found")
    return photo


def read_photo(session: Session, pet: Pet, photo_id: uuid.UUID) -> schemas.Photo:
    photo = session.scalar(select(Photo).where(Photo.id == photo_id, Photo.pet_id == pet.id))
    if photo is None:
        raise ApiError("not_found")
    return photo_view(photo)


def update_photo(
    session: Session, pet: Pet, photo_id: uuid.UUID, body: schemas.PhotoUpdate
) -> schemas.Photo:
    """촬영일은 참고값이라 바꿔도 게시물의 활동일은 그대로이다."""
    photo = _saved_photo(session, pet, photo_id)
    if "comment" in body.model_fields_set:
        photo.comment = body.comment or None
    if "taken_on" in body.model_fields_set and body.taken_on != photo.taken_on:
        photo.taken_on = body.taken_on
        photo.taken_source = "user" if body.taken_on else None
    session.commit()
    return photo_view(photo)


def delete_photo(session: Session, pet: Pet, photo_id: uuid.UUID) -> None:
    """활동은 남긴다. 마지막 사진이고 글도 없으면 게시물을 함께 지운다."""
    post_id = session.scalar(
        select(Photo.post_id).where(Photo.id == photo_id, Photo.pet_id == pet.id)
    )
    # 같은 게시물의 사진을 동시에 지워 빈 게시물이 남지 않게 게시물을 먼저 잠근다.
    post = session.get(FeedPost, post_id, with_for_update=True) if post_id else None
    if post is None:
        raise ApiError("not_found")
    photo = _saved_photo(session, pet, photo_id)
    enqueue_file_delete(session, [photo.storage_key, photo.thumbnail_key], photo.user_id)
    removed = photo.position
    session.delete(photo)
    session.flush()

    left = session.scalars(
        select(Photo.id).where(Photo.post_id == post.id).order_by(Photo.position)
    ).all()
    if not left and not post.content:
        session.delete(post)
    # 넘겨 보는 순서가 끊기지 않게 뒤 사진을 한 칸씩 당긴다.
    for position, later_id in enumerate(left, start=1):
        if removed and position >= removed:
            session.execute(update(Photo).where(Photo.id == later_id).values(position=position))
    session.commit()
