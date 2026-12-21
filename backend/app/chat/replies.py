"""챗봇 답변 메시지 만들기."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.chat.models import Conversation, Message
from app.chat.schemas import Card, Source


def add_reply(
    session: Session,
    conversation: Conversation,
    cards: Sequence[Card],
    after: datetime,
    sources: Sequence[Source] = (),
) -> Message:
    """after보다 늦은 시각을 넣어, 조회할 때 답변이 항상 질문 뒤에 오게 한다."""
    answered_at = max(datetime.now(UTC), after + timedelta(milliseconds=1))
    message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=" ".join(_sentence(card.title) for card in cards),
        result={
            "cards": [card.model_dump(mode="json") for card in cards],
            "sources": [source.model_dump(mode="json") for source in sources],
        },
        created_at=answered_at,
    )
    session.add(message)
    conversation.last_message_at = answered_at
    session.flush()
    return message


def _sentence(text: str) -> str:
    return text if text.endswith((".", "?", "!")) else f"{text}."
