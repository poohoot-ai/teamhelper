"""새 대화의 첫인사 (FR-018, 화면설계서 SCR-03 '새 대화의 첫인사').

- 예정된 일정, 지난 투약, 최근 증상, 최근 활동 순으로 하나만 골라 말하고 질문도 하나만 한다.
- AI를 부르지 않고 정해진 문장에 저장된 값을 넣는다. 기록과 일정은 읽기만 한다.
- 투약과 증상은 정해진 문구만 쓴다. 나아졌는지, 먹였는지 짐작하지 않고 다음 투약일도 말하지 않는다.
- 기록이 없다고 지적하지 않는다.
"""

import logging
from collections.abc import Callable
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.chat.models import Conversation, Message
from app.chat.replies import filled, josa, pick
from app.core.clock import KST
from app.health.models import HealthNote
from app.pets.models import Pet
from app.schedules import service as schedules

logger = logging.getLogger("crumbie.chat")

# 이 기간을 지난 기록은 '최근'으로 보지 않고 다음 순서로 넘어간다.
SCHEDULE_DAYS = 7
MEDICATION_DAYS = 45
SYMPTOM_DAYS = 7
ACTIVITY_DAYS = 7
_QUOTE = 30

HELLO = (
    "{name} 보호자님, 어서 오세요. 오늘 {with_name} 있었던 일을 들려주시면 소중히 남겨 둘게요.",
    "기다리고 있었어요. {name}의 산책, 미용, 건강 이야기를 편하게 들려주세요.",
    "반가워요, {name} 보호자님. {name}의 하루를 글이나 사진으로 들려주시면 차곡차곡 모아 둘게요.",
)
SCHEDULE = (
    "{name} 보호자님, 어서 오세요. {day} {name}의 {what} 일정이 있어요. 함께 확인해 볼까요?",
    "반가워요, {name} 보호자님. {day} {name}의 {what} 일정이 있어 살짝 말씀드려요. 같이 살펴볼까요?",
    "기다리고 있었어요. {name}의 {what} 일정이 {day} 있어요. 미리 함께 챙겨 볼까요?",
)
MEDICATION = (
    "{name} 보호자님, 안녕하세요. {day} {name}의 투약을 기록하셨어요. 새로 남길 내용이 있나요?"
)
SYMPTOM = (
    "{name} 보호자님, 안녕하세요. "
    "{day} {name}의 건강 메모에 “{quote}”라고 남기셨어요. 새로 남길 내용이 있나요?"
)
ACTIVITY = {
    "walk": "{name} 보호자님, 어서 오세요. {day} {with_name} 산책하신 이야기, 소중히 간직하고 있어요.",
    "vet": "{name} 보호자님, 어서 오세요. {day} {with_name} 병원에 다녀오시느라 애쓰셨어요.",
    "grooming": "{name} 보호자님, 어서 오세요. {day} {name_is} 미용한 이야기, 소중히 간직하고 있어요.",
    "other": "{name} 보호자님, 어서 오세요. "
    "{day} 있었던 {name}의 ‘{title}’ 이야기, 소중히 간직하고 있어요.",
}
ACTIVITY_QUESTIONS = (
    "오늘은 어떤 하루를 보내셨나요?",
    "오늘은 또 어떤 일이 있었나요?",
    "오늘 이야기도 들려주시겠어요?",
)
ACTIVITY_TODAY_QUESTION = "더 들려주실 이야기가 있나요?"

_SCHEDULES = {
    "vet": "병원",
    "medication": "투약",
    "vaccination": "접종",
    "grooming": "미용",
    "hygiene": "위생 관리",
    "walk": "산책",
    "exercise": "운동",
    "care": "돌봄",
    "training": "교육",
    "outing": "외출",
}


def add_greeting(session: Session, conversation: Conversation, pet: Pet, now: datetime) -> None:
    """대화를 만들 때 한 번만 부른다. 아직 주고받은 말이 없으므로 last_message_at은 비워 둔다."""
    previous = _previous(session, pet)
    session.add(
        Message(
            conversation_id=conversation.id,
            role="assistant",
            content=greeting_for(session, pet, now.astimezone(KST).date(), previous),
            result={"cards": [], "sources": []},
            created_at=now,
        )
    )
    session.flush()


def greeting_for(session: Session, pet: Pet, today: date, previous: str = "") -> str:
    for find in (_schedule, _medication, _symptom, _activity):
        if text := _safely(session, find, pet, today, previous):
            return text
    return pick(filled(HELLO, pet.name), previous)


_Find = Callable[[Session, Pet, date, str], str | None]


def _safely(session: Session, find: _Find, pet: Pet, today: date, previous: str) -> str | None:
    """하나를 읽지 못해도 대화는 시작하고 다음 기록으로 넘어간다."""
    try:
        with session.begin_nested():
            return find(session, pet, today, previous)
    except (SQLAlchemyError, LookupError, ValueError) as error:
        logger.warning("greeting skipped: %s %s", find.__name__, type(error).__name__)
        return None


def _previous(session: Session, pet: Pet) -> str:
    """이 아이의 대화에서 크럼비가 마지막으로 한 말."""
    query = (
        select(Message.content)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.pet_id == pet.id, Message.role == "assistant")
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(1)
    )
    return session.scalar(query) or ""


def _schedule(session: Session, pet: Pet, today: date, previous: str) -> str | None:
    found = schedules.upcoming(session, pet, 1)
    if not found or found[0].occurs_on > today + timedelta(days=SCHEDULE_DAYS):
        return None
    what = _SCHEDULES.get(found[0].schedule_type, "예정된")
    day = _day(found[0].occurs_on, today)
    return pick(filled(SCHEDULE, pet.name, day=day, what=what), previous)


def _medication(session: Session, pet: Pet, today: date, previous: str) -> str | None:
    note = _latest_note(session, pet, "medication", today, MEDICATION_DAYS)
    return note and MEDICATION.format(day=_day(note.noted_on, today), name=pet.name)


def _symptom(session: Session, pet: Pet, today: date, previous: str) -> str | None:
    note = _latest_note(session, pet, "symptom", today, SYMPTOM_DAYS)
    return note and SYMPTOM.format(
        day=_day(note.noted_on, today), name=pet.name, quote=_quote(note.content)
    )


def _latest_note(
    session: Session, pet: Pet, note_type: str, today: date, days: int
) -> HealthNote | None:
    return session.scalar(
        select(HealthNote)
        .where(
            HealthNote.pet_id == pet.id,
            HealthNote.note_type == note_type,
            HealthNote.noted_on.between(today - timedelta(days=days), today),
        )
        .order_by(HealthNote.noted_on.desc(), HealthNote.id.desc())
        .limit(1)
    )


def _activity(session: Session, pet: Pet, today: date, previous: str) -> str | None:
    activity = session.scalar(
        select(Activity)
        .where(
            Activity.pet_id == pet.id,
            Activity.occurred_on.between(today - timedelta(days=ACTIVITY_DAYS), today),
        )
        .order_by(Activity.occurred_on.desc(), Activity.id.desc())
        .limit(1)
    )
    if activity is None:
        return None
    line = ACTIVITY[activity.activity_type].format(
        day=_day(activity.occurred_on, today),
        name=pet.name,
        with_name=josa(pet.name, "과", "와"),
        name_is=josa(pet.name, "이", "가"),
        title=activity.title,
    )
    if activity.occurred_on == today:
        return f"{line} {ACTIVITY_TODAY_QUESTION}"
    return f"{line} {pick(ACTIVITY_QUESTIONS, previous)}"


def _day(day: date, today: date) -> str:
    near = {-2: "그제", -1: "어제", 0: "오늘", 1: "내일", 2: "모레"}
    if name := near.get((day - today).days):
        return name
    return f"{day.month}월 {day.day}일에"


def _quote(content: str) -> str:
    line = " ".join(content.split()).strip("“”\"'.")
    return line if len(line) <= _QUOTE else f"{line[:_QUOTE]}…"
