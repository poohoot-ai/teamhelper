"""챗봇 API (API-020, 024, 025)."""

import uuid

from fastapi import APIRouter

from app.chat.examples import CHAT_REPLY, CONVERSATION, MESSAGES
from app.chat.schemas import ChatReply, Conversation, Message, MessageCreate
from app.core.errors import error_responses
from app.core.idempotency import IdempotencyKeyHeader
from app.core.schemas import CursorDep, Page
from app.core.stub import example, stub_summary

router = APIRouter(prefix="/api/v1/conversations", tags=["chat"])


@router.post(
    "",
    status_code=201,
    response_model=Conversation,
    summary=stub_summary("API-020", "대화 시작"),
    responses={
        201: example(CONVERSATION),
        **error_responses("pet_required", access="USER", writes=True),
    },
)
def create_conversation() -> Conversation:
    return Conversation.model_validate(CONVERSATION)


@router.get(
    "/{conversation_id}/messages",
    response_model=Page[Message],
    summary=stub_summary("API-024", "메시지 조회"),
    responses={200: example(MESSAGES), **error_responses(access="OWNER")},
)
def list_messages(conversation_id: uuid.UUID, page: CursorDep) -> Page[Message]:
    return Page[Message].model_validate(MESSAGES)


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatReply,
    summary=stub_summary("API-025", "메시지 보내기"),
    responses={
        200: example(CHAT_REPLY),
        **error_responses(
            "too_many_requests",
            "ai_unavailable",
            "ai_timeout",
            access="OWNER",
            writes=True,
            idempotent=True,
        ),
    },
)
def send_message(
    conversation_id: uuid.UUID, body: MessageCreate, idempotency_key: IdempotencyKeyHeader
) -> ChatReply:
    return ChatReply.model_validate(CHAT_REPLY)
