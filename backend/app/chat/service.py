"""대화 시작, 메시지 조회, 메시지 보내기."""

import uuid
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.interfaces import AiServices
from app.albums.models import Album
from app.auth.models import User
from app.chat import schemas
from app.chat.greeting import add_greeting
from app.chat.models import Conversation, Message, MessageAttachment
from app.chat.recorder import Recorder
from app.chat.replies import add_reply
from app.core.errors import ApiError
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import CursorQuery, Page
from app.feed import uploads
from app.feed.models import FeedPost, Photo, UploadBatch
from app.health.models import HealthNote, MedicalVisit, TempDocument, WeightMeasurement
from app.pets.models import Pet
from app.schedules.models import Schedule, ScheduleOccurrence

MESSAGES_PER_MINUTE = 20
_TITLE_LENGTH = 60

_CARD_TARGETS = {
    "activity": Activity,
    "feed_post": FeedPost,
    "photo": Photo,
    "weight": WeightMeasurement,
    "health_note": HealthNote,
    "medical_visit": MedicalVisit,
    "medical_document": TempDocument,
    "schedule": Schedule,
    "occurrence": ScheduleOccurrence,
    "album": Album,
}


def create_conversation(session: Session, user: User) -> schemas.Conversation:
    pet = session.scalar(select(Pet).where(Pet.user_id == user.id))
    if pet is None:
        raise ApiError("pet_required")
    conversation = Conversation(user_id=user.id, pet_id=pet.id, created_by=user.id)
    session.add(conversation)
    session.flush()
    add_greeting(session, conversation, pet, datetime.now(UTC))
    session.commit()
    return schemas.Conversation.model_validate(conversation, from_attributes=True)


def _owned(
    session: Session, user: User, conversation_id: uuid.UUID, *, lock: bool = False
) -> Conversation:
    query = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    )
    if lock:  # 같은 대화에 동시에 보낸 메시지를 차례로 처리한다.
        query = query.with_for_update().execution_options(populate_existing=True)
    conversation = session.scalar(query)
    if conversation is None:
        raise ApiError("not_found")
    return conversation


# --- 조회 ---


def list_messages(
    session: Session, user: User, conversation_id: uuid.UUID, page: CursorQuery
) -> Page[schemas.Message]:
    _owned(session, user, conversation_id)
    query = select(Message).where(Message.conversation_id == conversation_id)
    if page.cursor:
        position = decode_cursor(page.cursor, datetime.fromisoformat)
        query = query.where(tuple_(Message.created_at, Message.id) < position)
    rows = session.scalars(
        query.order_by(Message.created_at.desc(), Message.id.desc()).limit(page.limit + 1)
    ).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    return Page[schemas.Message](
        items=_to_schemas(session, shown),
        next_cursor=encode_cursor(shown[-1].created_at.isoformat(), shown[-1].id)
        if has_more
        else None,
    )


def _to_schemas(session: Session, rows: Sequence[Message]) -> list[schemas.Message]:
    ids = [row.id for row in rows]
    photo_ids: dict[uuid.UUID, list[uuid.UUID]] = {}
    for message_id, photo_id in session.execute(
        select(MessageAttachment.message_id, MessageAttachment.photo_id)
        .join(Photo, Photo.id == MessageAttachment.photo_id)
        .where(MessageAttachment.message_id.in_(ids))
        .order_by(Photo.batch_position)
    ):
        photo_ids.setdefault(message_id, []).append(photo_id)
    uploads = {
        row.message_id: row.id
        for row in session.execute(
            select(UploadBatch.message_id, UploadBatch.id).where(UploadBatch.message_id.in_(ids))
        )
    }

    messages = []
    for row in rows:
        result = row.result or {}
        messages.append(
            schemas.Message(
                id=row.id,
                role=row.role,
                content=row.content,
                input_source=row.input_source,
                photo_upload_id=uploads.get(row.id),
                photo_ids=photo_ids.get(row.id, []),
                cards=result.get("cards", []),
                sources=result.get("sources", []),
                created_at=row.created_at,
            )
        )
    _mark_deleted_targets(session, [card for message in messages for card in message.cards])
    return messages


def _mark_deleted_targets(session: Session, cards: Iterable[schemas.Card]) -> None:
    """카드에는 기록 ID만 있으므로, 그 기록이 나중에 지워졌는지 조회할 때 확인한다."""
    by_type: dict[str, list[schemas.Card]] = {}
    for card in cards:
        if card.target:
            by_type.setdefault(card.target.type, []).append(card)
    for kind, group in by_type.items():
        model = _CARD_TARGETS[kind]
        targets = [card.target.id for card in group if card.target]
        alive = set(session.scalars(select(model.id).where(model.id.in_(targets))))
        for card in group:
            card.target_deleted = card.target is not None and card.target.id not in alive


# --- 보내기 ---


def _check_rate(session: Session, user: User, now: datetime) -> None:
    sent = session.scalar(
        select(func.count())
        .select_from(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            Conversation.user_id == user.id,
            Message.role == "user",
            Message.created_at > now - timedelta(minutes=1),
        )
    )
    if (sent or 0) >= MESSAGES_PER_MINUTE:
        raise ApiError("too_many_requests", headers={"Retry-After": "60"})


def send_message(
    session: Session,
    user: User,
    conversation_id: uuid.UUID,
    body: schemas.MessageCreate,
    ai: AiServices,
) -> schemas.ChatReply:
    """run_once 안에서 부른다. 실패하면 메시지와 기록이 모두 저장되지 않는다."""
    conversation = _owned(session, user, conversation_id, lock=True)
    now = datetime.now(UTC)
    _check_rate(session, user, now)

    content = body.content or ""
    if conversation.last_message_at is None:
        conversation.title = " ".join(content.split())[:_TITLE_LENGTH] or "사진 기록"
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=content,
        input_source=body.input_source,
        created_at=now,
    )
    session.add(user_message)
    session.flush()

    pet = session.get_one(Pet, conversation.pet_id)
    batch = (
        uploads.attach_message(session, pet, body.photo_upload_id, user_message)
        if body.photo_upload_id
        else None
    )
    recorded = Recorder(
        session,
        user=user,
        pet=pet,
        conversation=conversation,
        message=user_message,
        now=now,
        batch=batch,
    ).record(ai)

    user_message.intents = recorded.intents
    assistant_message = add_reply(
        session, conversation, recorded.cards, after=now, sources=recorded.sources
    )

    user_out, assistant_out = _to_schemas(session, [user_message, assistant_message])
    return schemas.ChatReply(
        user_message=user_out,
        assistant_message=assistant_out,
        conversation_state=conversation.state,
    )
