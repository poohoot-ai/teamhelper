"""사진 업로드: 올리기, 메시지 연결, 조회, 확인, 취소 (API 설계서 4.1)."""

import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.ai.interfaces import PHOTOS_PER_REVIEW
from app.ai.schemas import ExtractedActivity
from app.auth.models import User
from app.chat.models import Conversation, Message, MessageAttachment
from app.core.errors import ApiError, ErrorDetail
from app.core.ids import uuid7
from app.core.jobs import enqueue, enqueue_file_delete
from app.core.schemas import Ref
from app.core.storage import FileStorage
from app.feed import schemas
from app.feed.images import clean_image
from app.feed.models import FeedPost, Photo, UploadBatch
from app.feed.proposal import Proposal, SpokenActivity, read_proposal, write_proposal
from app.feed.saving import GroupToSave, save_groups
from app.feed.views import photo_view, post_views
from app.pets.models import Pet

KEEP_UNCONFIRMED = timedelta(days=7)
_OPEN = ("reviewing", "awaiting_confirmation")


# --- 올리기 ---


def create_upload(
    session: Session,
    pet: Pet,
    files: Sequence[bytes],
    taken_on: date | None,
    storage: FileStorage,
    saved_keys: list[str],
) -> schemas.PhotoUpload:
    """모두 검사한 뒤 저장한다. 한 장이라도 잘못되면 아무것도 남기지 않는다.

    저장한 파일 경로를 saved_keys에 적어, 실패하면 부른 쪽에서 파일을 지울 수 있게 한다.
    """
    images = [clean_image(data) for data in files]
    now = datetime.now(UTC)
    batch = UploadBatch(user_id=pet.user_id, pet_id=pet.id, expires_at=now + KEEP_UNCONFIRMED)
    session.add(batch)
    session.flush()
    for position, image in enumerate(images, start=1):
        base = f"photos/{pet.user_id}/{uuid7()}"
        original_key, thumbnail_key = f"{base}.jpg", f"{base}-thumbnail.jpg"
        for key, data in ((original_key, image.original), (thumbnail_key, image.thumbnail)):
            saved_keys.append(key)
            storage.save(key, data)
        session.add(
            Photo(
                user_id=pet.user_id,
                pet_id=pet.id,
                batch_id=batch.id,
                batch_position=position,
                storage_key=original_key,
                thumbnail_key=thumbnail_key,
                mime_type="image/jpeg",
                width=image.width,
                height=image.height,
                size_bytes=len(image.original),
                taken_on=taken_on or image.taken_on,
                taken_source="user" if taken_on else "exif" if image.taken_on else None,
                posted_at=now,
            )
        )
    review_count = (len(images) + PHOTOS_PER_REVIEW - 1) // PHOTOS_PER_REVIEW
    for review_no in range(1, review_count + 1):
        payload = {"upload_batch_id": str(batch.id), "review_no": review_no}
        enqueue(session, "photo_review", payload, pet.user_id)
    return upload_view(session, batch)


# --- 메시지 연결 ---


def attach_message(
    session: Session, pet: Pet, upload_id: uuid.UUID, message: Message
) -> UploadBatch:
    """메시지를 보내야 그룹 제안과 저장으로 넘어간다. 업로드 1개는 메시지 1개에만 붙는다."""
    batch = _owned_batch(session, pet, upload_id, lock=True)
    if batch.status != "reviewing" or batch.message_id is not None:
        raise ApiError("invalid_status")
    batch.message_id = message.id
    session.add_all(
        MessageAttachment(message_id=message.id, kind="photo", photo_id=photo.id)
        for photo in batch_photos(session, batch)
    )
    session.flush()
    return batch


def hold_activities(
    session: Session, batch: UploadBatch, activities: Sequence[ExtractedActivity]
) -> None:
    """글에서 확인한 활동은 그룹이 정해질 때까지 저장하지 않고 들고 있는다."""
    spoken = [SpokenActivity(**item.model_dump()) for item in activities]
    write_proposal(batch, Proposal(activities=spoken))
    session.flush()
    request_grouping(session, batch)


def request_grouping(session: Session, batch: UploadBatch) -> None:
    """검수가 모두 끝나고 메시지도 왔으면 그룹 제안을 시작한다. 묶음을 잠근 채로 부른다."""
    if batch.status != "reviewing" or batch.message_id is None:
        return
    pending = session.scalar(
        select(func.count())
        .select_from(Photo)
        .where(Photo.batch_id == batch.id, Photo.review_status == "pending")
    )
    if not pending:
        enqueue(session, "photo_group", {"upload_batch_id": str(batch.id)}, batch.user_id)


# --- 조회 ---


def _owned_batch(
    session: Session, pet: Pet, upload_id: uuid.UUID, *, lock: bool = False
) -> UploadBatch:
    query = select(UploadBatch).where(UploadBatch.id == upload_id, UploadBatch.pet_id == pet.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    batch = session.scalar(query)
    if batch is None:
        raise ApiError("not_found")
    return batch


def batch_photos(session: Session, batch: UploadBatch) -> list[Photo]:
    return list(
        session.scalars(
            select(Photo).where(Photo.batch_id == batch.id).order_by(Photo.batch_position)
        )
    )


def upload_view(session: Session, batch: UploadBatch) -> schemas.PhotoUpload:
    photos = batch_photos(session, batch)
    groups, posts = [], []
    if batch.status == "awaiting_confirmation":
        groups = [
            schemas.PhotoGroup.model_validate(group, from_attributes=True)
            for group in read_proposal(batch).groups
        ]
    if batch.status == "completed":
        post_ids = dict.fromkeys(photo.post_id for photo in photos if photo.post_id)
        posts = [
            Ref(type="feed_post", id=post.id, date=post.activity_date)
            for post in session.scalars(
                select(FeedPost).where(FeedPost.id.in_(post_ids)).order_by(FeedPost.id)
            )
        ]
    return schemas.PhotoUpload(
        id=batch.id,
        status=batch.status,
        photos=[photo_view(photo) for photo in photos],
        reviewed_count=sum(photo.review_status != "pending" for photo in photos),
        groups=groups,
        feed_posts=posts,
        expires_at=batch.expires_at,
    )


def read_upload(session: Session, pet: Pet, upload_id: uuid.UUID) -> schemas.PhotoUpload:
    return upload_view(session, _owned_batch(session, pet, upload_id))


# --- 확인 ---


def lock_conversation_of(session: Session, batch: UploadBatch) -> Conversation | None:
    """대화를 먼저, 묶음을 나중에 잠근다. 메시지 보내기와 순서가 같아 서로 막히지 않는다."""
    return session.scalar(
        select(Conversation)
        .join(Message, Message.conversation_id == Conversation.id)
        .where(Message.id == batch.message_id)
        .with_for_update(of=Conversation)
        .execution_options(populate_existing=True)
    )


def _invalid_groups(reason: str) -> ApiError:
    return ApiError("validation_error", details=[ErrorDetail(field="groups", reason=reason)])


def confirm_upload(
    session: Session, user: User, pet: Pet, upload_id: uuid.UUID, body: schemas.PhotoConfirmation
) -> list[schemas.FeedPost]:
    """보호자가 확인한 그룹대로 저장한다. run_once 안에서 부른다."""
    conversation = lock_conversation_of(session, _owned_batch(session, pet, upload_id))
    batch = _owned_batch(session, pet, upload_id, lock=True)
    if batch.status != "awaiting_confirmation":
        raise ApiError("invalid_status")

    photos = {photo.id: photo for photo in batch_photos(session, batch)}
    chosen = [photo_id for group in body.groups for photo_id in group.photo_ids]
    if set(chosen) != set(photos) or len(chosen) != len(photos):
        raise _invalid_groups("올린 사진이 모두 한 그룹에만 들어 있어야 해요.")
    _check_shared_activities(body.groups)

    proposal = read_proposal(batch)
    groups = [
        GroupToSave(
            photos=[photos[photo_id] for photo_id in group.photo_ids],
            content=group.content or None,
            activity_type=group.activity_type,
            activity_key=group.activity_key,
            activity_date=group.activity_date,
            tags=group.tags,
        )
        for group in body.groups
    ]
    batch.was_corrected = _was_corrected(proposal, body.groups)
    posts = save_groups(session, user.id, batch, proposal, groups, conversation)
    return post_views(session, posts)


def _check_shared_activities(groups: Sequence[schemas.PhotoGroupInput]) -> None:
    """activity_key가 같으면 활동 1건이므로 유형과 날짜도 같아야 한다."""
    seen: dict[str, tuple[str, date]] = {}
    for group in groups:
        if group.activity_type is None or group.activity_key is None:
            continue
        value = (group.activity_type, group.activity_date)
        if seen.setdefault(group.activity_key, value) != value:
            raise _invalid_groups("같은 활동으로 묶은 그룹은 활동 유형과 날짜가 같아야 해요.")


def _was_corrected(proposal: Proposal, groups: Sequence[schemas.PhotoGroupInput]) -> bool:
    proposed = {(frozenset(group.photo_ids), group.activity_type) for group in proposal.groups}
    return proposed != {(frozenset(group.photo_ids), group.activity_type) for group in groups}


# --- 취소와 정리 ---


def _remove_photos(session: Session, batch: UploadBatch) -> None:
    keys = [
        key
        for photo in batch_photos(session, batch)
        for key in (photo.storage_key, photo.thumbnail_key)
    ]
    enqueue_file_delete(session, keys, batch.user_id)
    session.execute(
        delete(Photo).where(Photo.batch_id == batch.id).execution_options(synchronize_session=False)
    )


def cancel_upload(session: Session, pet: Pet, upload_id: uuid.UUID) -> None:
    batch = _owned_batch(session, pet, upload_id, lock=True)
    if batch.status not in _OPEN:
        raise ApiError("invalid_status")
    _remove_photos(session, batch)
    batch.status = "cancelled"
    batch.proposal = None
    session.commit()


def delete_expired(engine: Engine) -> int:
    """확인하지 않고 7일이 지난 묶음을 사진과 함께 지운다 (DB 설계서 9.3)."""
    count = 0
    with Session(engine) as session:
        while batch := session.scalar(
            select(UploadBatch)
            .where(UploadBatch.status.in_(_OPEN), UploadBatch.expires_at <= func.now())
            .limit(1)
            .with_for_update(skip_locked=True)
        ):
            _remove_photos(session, batch)
            session.delete(batch)
            session.commit()
            count += 1
    return count
