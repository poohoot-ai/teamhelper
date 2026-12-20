"""저장한 활동에 빠진 내용을 하나만 이어서 묻는다."""

from collections.abc import Iterable

from app.activities.models import Activity
from app.chat import cards
from app.chat.models import Conversation
from app.chat.schemas import Card

# 증상을 듣고 진단을 유도하는 질문은 넣지 않는다.
_QUESTIONS = {
    "walk": "산책은 얼마나 했어요?",
    "vet": "병원에서 무엇을 했어요?",
    "grooming": "어떤 미용을 했어요?",
}


def ask_follow_up(conversation: Conversation, activities: Iterable[Activity]) -> Card | None:
    """되묻는 중이거나 이미 물은 것이 있으면 묻지 않는다."""
    if conversation.state != "idle" or conversation.follow_up:
        return None
    for activity in activities:
        question = _QUESTIONS.get(activity.activity_type)
        if question is None or activity.description:
            continue
        conversation.follow_up = {
            "target": {"type": "activity", "id": str(activity.id)},
            "field": "description",
            "question": question,
        }
        return cards.follow_up(activity.id, activity.occurred_on, question)
    return None
