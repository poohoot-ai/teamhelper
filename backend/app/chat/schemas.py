"""챗봇 요청·응답 모델 (API 설계서 5.3, 6.5, 6.8~6.13)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.chat.examples import MESSAGE_CREATE
from app.core.errors import field_error
from app.core.schemas import Ref

ConversationState = Literal["idle", "awaiting_clarification"]
InputSource = Literal["text", "voice"]
CardKind = Literal[
    "saved",
    "question",
    "follow_up",
    "photo_review",
    "draft",
    "warning",
    "answer",
    "search_results",
    "notice",
]


class Conversation(BaseModel):
    """대화 (6.5)"""

    id: uuid.UUID
    title: str
    state: ConversationState
    last_message_at: datetime | None
    created_at: datetime


class CardDetail(BaseModel):
    """카드 항목 (6.9)"""

    label: str
    value: str
    badge: str | None


class CardAction(BaseModel):
    """카드 버튼 (6.10)"""

    id: str
    label: str


class Card(BaseModel):
    """결과 카드 (6.8)"""

    kind: CardKind
    title: str
    body: str | None
    target: Ref | None
    target_deleted: bool
    details: list[CardDetail]
    post_ids: list[uuid.UUID]
    photo_upload_id: uuid.UUID | None
    actions: list[CardAction]


class Source(BaseModel):
    """정보 출처 (6.11)"""

    title: str
    source_org: str
    source_url: str
    source_updated_on: date


class Message(BaseModel):
    """메시지 (6.12)"""

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    input_source: InputSource | None
    photo_upload_id: uuid.UUID | None
    photo_ids: list[uuid.UUID]
    cards: list[Card]
    sources: list[Source]
    created_at: datetime


class ChatReply(BaseModel):
    """챗봇 응답 (6.13)"""

    user_message: Message
    assistant_message: Message
    conversation_state: ConversationState


class MessageCreate(BaseModel):
    """메시지 보내기 요청 (API-025)"""

    model_config = ConfigDict(json_schema_extra={"example": MESSAGE_CREATE})

    content: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    input_source: InputSource
    photo_upload_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _content_or_photos(self) -> Self:
        if not self.content and self.photo_upload_id is None:
            raise field_error("content", "사진이 없으면 글을 입력해 주세요.")
        return self
