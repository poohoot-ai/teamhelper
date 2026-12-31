"""저장한 활동에 빠진 내용을 하나만 이어서 묻는다."""

import re
from collections.abc import Iterable

from app.activities.models import Activity
from app.chat import cards
from app.chat.models import Conversation
from app.chat.schemas import Card

# 이미 말한 내용은 다시 묻지 않도록, 질문마다 답이 들어 있는지 볼 표현을 함께 둔다.
# 증상을 듣고 진단을 유도하는 질문은 넣지 않는다.
_LENGTH = re.compile(r"\d+\s*(?:분|시간)|한\s*시간|반\s*시간")
_PLACE = re.compile(r"[가-힣]에서|공원|동네|한강|숲|바다")
_QUESTIONS: dict[str, tuple[tuple[str, re.Pattern[str] | None], ...]] = {
    "walk": (
        ("산책은 얼마나 하고 오셨어요?", _LENGTH),
        ("산책은 어디로 다녀오셨어요?", _PLACE),
        ("산책하면서 기억에 남는 순간이 있었나요?", None),
    ),
    "vet": (("병원에서는 무엇을 하고 오셨어요?", None),),
    "grooming": (("이번에는 어떤 미용을 했어요?", None),),
    "other": (("그때 이야기를 조금 더 들려주시겠어요?", None),),
}


def _question(activity: Activity) -> str | None:
    said = activity.raw_text or ""
    for question, answered in _QUESTIONS.get(activity.activity_type, ()):
        if answered is None or not answered.search(said):
            return question
    return None


def ask_follow_up(conversation: Conversation, activities: Iterable[Activity]) -> Card | None:
    """되묻는 중이거나 이미 물은 것이 있으면 묻지 않는다."""
    if conversation.state != "idle" or conversation.follow_up:
        return None
    for activity in activities:
        question = _question(activity)
        if question is None or activity.description:
            continue
        conversation.follow_up = {
            "target": {"type": "activity", "id": str(activity.id)},
            "field": "description",
            "question": question,
        }
        return cards.follow_up(activity.id, activity.occurred_on, question)
    return None
