"""결과 카드 만들기 (API 설계서 6.8)."""

import uuid
from datetime import date
from decimal import Decimal

from app.activities.models import Activity
from app.chat.schemas import Card, CardDetail, CardKind
from app.core.schemas import Ref
from app.health.models import HealthNote
from app.health.service import SavedWeight

_ACTIVITY_NAMES = {"walk": "산책", "vet": "병원 방문", "grooming": "미용", "other": "활동"}
_TIME_NAMES = {"morning": "아침", "afternoon": "오후", "evening": "저녁"}
_NOTE_NAMES = {"symptom": "증상", "medication": "투약", "other": "기타"}


def _card(
    kind: CardKind,
    title: str,
    *,
    body: str | None = None,
    target: Ref | None = None,
    details: list[CardDetail] | None = None,
) -> Card:
    return Card(
        kind=kind,
        title=title,
        body=body,
        target=target,
        target_deleted=False,
        details=details or [],
        post_ids=[],
        photo_upload_id=None,
        actions=[],
    )


def _day(label: str, value: date, is_default: bool) -> CardDetail:
    badge = "posting_default" if is_default else None
    return CardDetail(label=label, value=value.isoformat(), badge=badge)


def _text(label: str, value: str) -> CardDetail:
    return CardDetail(label=label, value=value, badge=None)


def _activity_ref(activity: Activity) -> Ref:
    return Ref(type="activity", id=activity.id, date=activity.occurred_on)


def format_kg(weight: Decimal) -> str:
    return f"{weight.normalize():f}kg"


def saved_activity(activity: Activity, *, updated: bool = False) -> Card:
    name = _ACTIVITY_NAMES[activity.activity_type]
    details = [_day("활동일", activity.occurred_on, activity.date_source == "posting_default")]
    if activity.time_of_day:
        details.append(_text("시간대", _TIME_NAMES[activity.time_of_day]))
    if activity.occurred_time:
        details.append(_text("시각", activity.occurred_time.strftime("%H:%M")))
    if updated and activity.description:
        details.append(_text("내용", activity.description))
    title = f"{name} 기록에 내용을 더했어요" if updated else f"{name} 기록을 저장했어요"
    return _card("saved", title, target=_activity_ref(activity), details=details)


def saved_post(post_id: uuid.UUID, day: date, date_source: str) -> Card:
    return _card(
        "saved",
        "사진을 피드에 저장했어요",
        target=Ref(type="feed_post", id=post_id, date=day),
        details=[_day("활동일", day, date_source == "posting_default")],
    )


def photo_review(upload_id: uuid.UUID) -> Card:
    card = _card("photo_review", "사진을 확인하고 있어요")
    card.photo_upload_id = upload_id
    return card


def saved_note(note: HealthNote, is_default_day: bool) -> Card:
    return _card(
        "saved",
        "건강 메모를 저장했어요",
        target=Ref(type="health_note", id=note.id, date=note.noted_on),
        details=[
            _day("기록일", note.noted_on, is_default_day),
            _text("유형", _NOTE_NAMES[note.note_type]),
            _text("내용", note.content),
        ],
    )


def saved_weight(saved: SavedWeight, is_default_day: bool) -> Card:
    row, before = saved.row, saved.replaced_kg
    return _card(
        "saved",
        "몸무게를 저장했어요" if before is None else "몸무게를 바꿨어요",
        body=None if before is None else f"같은 날 저장한 {format_kg(before)}을 바꿨어요.",
        target=Ref(type="weight", id=row.id, date=row.measured_on),
        details=[
            _text("몸무게", format_kg(row.weight_kg)),
            _day("측정일", row.measured_on, is_default_day),
        ],
    )


def ask_weight_unit(value: Decimal) -> Card:
    return _card("question", f"{value.normalize():f}의 단위가 kg인가요, g인가요?")


def follow_up(activity_id: uuid.UUID, day: date, question: str) -> Card:
    return _card("follow_up", question, target=Ref(type="activity", id=activity_id, date=day))


def notice(title: str, body: str | None = None) -> Card:
    return _card("notice", title, body=body)
