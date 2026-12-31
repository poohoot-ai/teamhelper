"""챗봇 기록 저장, 되묻기, 후속 질문, 접근 제한 테스트."""

import re
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise
from typing import Any

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.errors import AiTimeoutError
from app.ai.fakes import fake_ai_services
from app.ai.provider import get_ai_services
from app.chat import greeting, replies, service
from app.chat.models import Conversation, Message
from app.chat.replies import Saved, record_reply, talk_reply
from app.core.clock import today_kst
from app.core.ids import uuid7
from app.feed.models import FeedPost
from app.health.models import HealthNote, WeightMeasurement
from app.main import app
from app.pets.models import Pet
from app.schedules.models import Schedule, ScheduleOccurrence
from tests.conftest import Member


def _rows(db: Session, model: type, member: Member) -> list:
    db.expire_all()
    db.rollback()
    return list(db.scalars(select(model).where(model.pet_id == member.pet_id).order_by(model.id)))


def _kinds(reply: dict) -> list[str]:
    return [card["kind"] for card in reply["assistant_message"]["cards"]]


def test_activity_and_post_are_saved_together(member: Member, db: Session):
    reply = member.say(member.talk(), "초코랑 공원에서 산책했어")
    activity, post = _rows(db, Activity, member)[0], _rows(db, FeedPost, member)[0]
    me = uuid.UUID(member.get("/me").json()["id"])
    assert (activity.activity_type, activity.occurred_on) == ("walk", today_kst())
    assert (activity.date_source, activity.time_of_day) == ("posting_default", None)
    assert activity.raw_text == "초코랑 공원에서 산책했어"
    assert (post.activity_id, post.content) == (activity.id, "초코랑 공원에서 산책했어")
    assert activity.created_by == post.created_by == me

    card = reply["assistant_message"]["cards"][0]
    assert card["target"] == {
        "type": "activity",
        "id": str(activity.id),
        "date": today_kst().isoformat(),
    }
    assert card["details"][0]["badge"] == "posting_default"
    assert _kinds(reply) == ["saved", "follow_up"]


def test_one_sentence_becomes_separate_records(member: Member, db: Session):
    reply = member.say(member.talk(), "어제 병원 다녀왔고 기침을 두 번 했어, 5.2kg이야")
    yesterday = today_kst() - timedelta(days=1)
    activity, note = _rows(db, Activity, member)[0], _rows(db, HealthNote, member)[0]
    weight = _rows(db, WeightMeasurement, member)[0]
    assert (activity.activity_type, activity.date_source) == ("vet", "user")
    assert {activity.occurred_on, note.noted_on, weight.measured_on} == {yesterday}
    assert weight.weight_kg == Decimal("5.20")
    assert activity.created_by == note.created_by == weight.created_by is not None
    assert _kinds(reply) == ["saved", "saved", "saved", "follow_up"]
    assert len(_rows(db, FeedPost, member)) == 1


def test_symptom_alone_makes_no_post(member: Member, db: Session):
    member.say(member.talk(), "기침을 두 번 했어")
    assert not _rows(db, Activity, member) and not _rows(db, FeedPost, member)
    assert member.get(f"/pets/{member.pet_id}/stats", period="week").json()["counts"] is None


def test_same_request_is_saved_once(member: Member, db: Session):
    talk, key = member.talk(), uuid7()
    first = member.say(talk, "산책했어", key)
    assert member.say(talk, "산책했어", key) == first
    assert len(_rows(db, Activity, member)) == len(_rows(db, FeedPost, member)) == 1
    other = member.post(
        f"/conversations/{talk}/messages", {"content": "미용했어", "input_source": "text"}, key
    )
    assert other.json()["error"]["code"] == "idempotency_key_reused"


def test_same_request_at_once_is_saved_once(member: Member, db: Session):
    talk, key = member.talk(), uuid7()
    body = {"content": "산책했어", "input_source": "text"}
    path = f"/conversations/{talk}/messages"
    with ThreadPoolExecutor(4) as pool:
        codes = {r.status_code for r in pool.map(lambda _: member.post(path, body, key), range(4))}
    assert codes <= {200, 409} and 200 in codes
    assert len(_rows(db, Activity, member)) == 1


# --- 되묻기 ---


def test_weight_without_unit_is_asked(member: Member, db: Session):
    talk = member.talk()
    asked = member.say(talk, "초코 4.5")
    assert _kinds(asked) == ["question"]
    assert asked["conversation_state"] == "awaiting_clarification"
    assert not _rows(db, WeightMeasurement, member)

    answered = member.say(talk, "kg이야")
    assert answered["conversation_state"] == "idle"
    weights = member.get(f"/pets/{member.pet_id}/weights").json()["items"]
    assert [(item["weight_kg"], item["source"]) for item in weights] == [(4.5, "chat")]


def test_unit_question_is_dropped_when_topic_changes(member: Member, db: Session):
    talk = member.talk()
    member.say(talk, "초코 4.5")
    changed = member.say(talk, "산책했어")
    assert changed["conversation_state"] == "idle"
    assert len(_rows(db, Activity, member)) == 1
    member.say(talk, "kg")
    assert not _rows(db, WeightMeasurement, member)


def test_clear_part_is_saved_while_asking(member: Member, db: Session):
    reply = member.say(member.talk(), "초코 산책했고 몸무게 4.5")
    assert _kinds(reply) == ["saved", "question"]
    assert len(_rows(db, Activity, member)) == 1


def test_same_day_weight_is_replaced(member: Member, db: Session):
    talk = member.talk()
    member.say(talk, "5.2kg이야")
    card = member.say(talk, "5300g이야")["assistant_message"]["cards"][0]
    assert card["title"] == "몸무게를 바꿨어요" and "5.2kg" in card["body"]
    assert [row.weight_kg for row in _rows(db, WeightMeasurement, member)] == [Decimal("5.30")]


@pytest.mark.parametrize("text", ["151kg이야", "0kg이야", "1g이야"])
def test_impossible_weight_is_not_saved(text: str, member: Member, db: Session):
    assert _kinds(member.say(member.talk(), text)) == ["notice"]
    assert not _rows(db, WeightMeasurement, member)


# --- 후속 질문 ---


@pytest.mark.parametrize("answer", ["30분 했어", "30분 산책했어"])
def test_follow_up_answer_updates_record(answer: str, member: Member, db: Session):
    talk = member.talk()
    member.say(talk, "산책했어")
    reply = member.say(talk, answer)
    activities = _rows(db, Activity, member)
    assert [activity.description for activity in activities] == [answer]
    assert len(_rows(db, FeedPost, member)) == 1
    assert _kinds(reply) == ["saved"]


def test_follow_up_is_not_repeated(member: Member, db: Session):
    talk = member.talk()
    member.say(talk, "산책했어")
    assert _kinds(member.say(talk, "기침을 했어")) == ["saved"]
    assert _rows(db, Activity, member)[0].description is None
    assert _kinds(member.say(talk, "30분")) == ["notice"]


def test_follow_up_to_deleted_record(member: Member, db: Session):
    talk = member.talk()
    member.say(talk, "산책했어")
    db.execute(delete(Activity).where(Activity.pet_id == member.pet_id))
    db.commit()
    assert _kinds(member.say(talk, "30분")) == ["notice"]
    cards = member.get(f"/conversations/{talk}/messages").json()["items"][2]["cards"]
    assert {card["target_deleted"] for card in cards} == {True}


# --- 저장하지 않는 경우 ---


@pytest.mark.parametrize("text", ["안녕", "내일 산책할 거야"])
def test_notice_saves_nothing(text: str, member: Member, db: Session):
    assert _kinds(member.say(member.talk(), text)) == ["notice"]
    assert not _rows(db, Activity, member) and not _rows(db, HealthNote, member)


def test_eating_advises_a_vet(member: Member, db: Session):
    reply = member.say(member.talk(), "초코가 포도를 먹었어")
    assert "동물병원" in reply["assistant_message"]["content"]
    assert len(_rows(db, HealthNote, member)) == 1


def test_ai_failure_saves_nothing_and_can_be_retried(member: Member, db: Session):
    class Broken:
        def extract(self, text: str, context: object) -> None:
            raise AiTimeoutError

    talk, key = member.talk(), uuid7()
    path, body = f"/conversations/{talk}/messages", {"content": "산책했어", "input_source": "text"}
    app.dependency_overrides[get_ai_services] = lambda: replace(
        fake_ai_services(), record_extractor=Broken()
    )
    failed = member.post(path, body, key)
    assert (failed.status_code, failed.json()["error"]["code"]) == (504, "ai_timeout")
    assert [item["role"] for item in member.get(path).json()["items"]] == ["assistant"]  # 첫인사
    del app.dependency_overrides[get_ai_services]
    assert member.post(path, body, key).status_code == 200
    assert len(_rows(db, Activity, member)) == 1


# --- 대화와 접근 제한 ---


def test_messages_are_paged_newest_first(member: Member):
    talk = member.talk()
    for text in ("산책했어", "기침했어", "안녕"):
        member.say(talk, text)
    seen, cursor = [], None
    for _ in range(4):
        params = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        page = member.get(f"/conversations/{talk}/messages", **params).json()
        seen += page["items"]
        cursor = page["next_cursor"]
    assert cursor is None
    assert [item["role"] for item in seen] == ["assistant", "user"] * 3 + ["assistant"]
    assert [item["content"] for item in seen if item["role"] == "user"] == [
        "안녕",
        "기침했어",
        "산책했어",
    ]
    bad = member.get(f"/conversations/{talk}/messages", cursor="???")
    assert bad.json()["error"]["details"][0]["field"] == "cursor"


def test_conversation_gets_title(member: Member, db: Session):
    talk = member.talk()
    member.say(talk, "산책했어")
    assert db.get_one(Conversation, uuid.UUID(talk)).title == "산책했어"


def test_pet_is_required(new_member: Callable[..., Member]):
    response = new_member(with_pet=False).post("/conversations")
    assert (response.status_code, response.json()["error"]["code"]) == (409, "pet_required")


def test_other_member_gets_404(member: Member, new_member: Callable[..., Member], db: Session):
    other, talk = new_member(), member.talk()
    body = {"content": "산책했어", "input_source": "text"}
    responses = [
        other.get(f"/conversations/{talk}/messages"),
        other.post(f"/conversations/{talk}/messages", body),
        other.get(f"/pets/{member.pet_id}/weights"),
        other.get(f"/pets/{member.pet_id}/health-notes"),
        other.get(f"/pets/{member.pet_id}/stats", period="week"),
    ]
    assert {response.status_code for response in responses} == {404}
    assert db.scalar(select(func.count()).where(Message.conversation_id == talk)) == 1  # 첫인사


@pytest.mark.parametrize("content", [" ", "가" * 2001])
def test_bad_message_is_400(content: str, member: Member):
    path = f"/conversations/{member.talk()}/messages"
    response = member.post(path, {"content": content, "input_source": "text"})
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "content"


def test_unknown_photo_upload_is_404(member: Member):
    body = {"content": "산책", "input_source": "text", "photo_upload_id": str(uuid7())}
    path = f"/conversations/{member.talk()}/messages"
    assert member.post(path, body).status_code == 404


def test_too_many_messages(member: Member, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(service, "MESSAGES_PER_MINUTE", 2)
    talk = member.talk()
    member.say(talk, "안녕")
    member.say(talk, "안녕")
    body = {"content": "안녕", "input_source": "text"}
    response = member.post(f"/conversations/{talk}/messages", body)
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"


# --- 새 대화의 첫인사 ---


def _greeting(member: Member) -> str:
    items = member.get(f"/conversations/{member.talk()}/messages").json()["items"]
    assert [(item["role"], item["cards"]) for item in items] == [("assistant", [])]
    return items[0]["content"]


def _pet(db: Session, member: Member) -> Pet:
    return db.scalars(select(Pet).where(Pet.id == uuid.UUID(member.pet_id))).one()


def _plan(db: Session, member: Member, kind: str, day: date, status: str = "planned") -> Schedule:
    pet = _pet(db, member)
    schedule = Schedule(
        pet_id=pet.id,
        user_id=pet.user_id,
        title="비밀 일정 이름",
        schedule_type=kind,
        starts_on=day,
        generated_until=day,
    )
    db.add(schedule)
    db.flush()
    db.add(
        ScheduleOccurrence(schedule_id=schedule.id, original_date=day, occurs_on=day, status=status)
    )
    db.commit()
    return schedule


def _note(db: Session, member: Member, kind: str, content: str, day: date) -> None:
    pet = _pet(db, member)
    db.add(
        HealthNote(
            pet_id=pet.id, user_id=pet.user_id, note_type=kind, content=content, noted_on=day
        )
    )
    db.commit()


def test_greeting_without_records_guides(member: Member):
    text = _greeting(member)
    assert text in replies.filled(greeting.HELLO, "초코")
    assert "없" not in text


def test_greeting_picks_one_by_priority(member: Member, db: Session):
    today = today_kst()
    member.say(member.talk(), "어제 산책했어")
    _note(db, member, "symptom", "기침을 두 번 했어", today - timedelta(days=2))
    _note(db, member, "medication", "심장사상충 약", today - timedelta(days=30))
    schedule = _plan(db, member, "grooming", today + timedelta(days=1))

    text = _greeting(member)
    assert "내일" in text and "미용 일정" in text
    assert "비밀" not in text and text.count("?") == 1
    row = db.scalars(
        select(ScheduleOccurrence).where(ScheduleOccurrence.schedule_id == schedule.id)
    ).one()
    db.refresh(row)
    assert (row.status, row.activity_id) == ("planned", None)

    db.delete(schedule)
    db.commit()
    day = today - timedelta(days=30)
    assert _greeting(member) == (
        f"초코 보호자님, 안녕하세요. {day.month}월 {day.day}일에 초코의 투약을 기록하셨어요. 새로 남길 내용이 있나요?"
    )
    db.execute(delete(HealthNote).where(HealthNote.note_type == "medication"))
    db.commit()
    assert _greeting(member) == (
        "초코 보호자님, 안녕하세요. "
        "그제 초코의 건강 메모에 “기침을 두 번 했어”라고 남기셨어요. 새로 남길 내용이 있나요?"
    )
    db.execute(delete(HealthNote).where(HealthNote.pet_id == uuid.UUID(member.pet_id)))
    db.commit()
    assert _greeting(member).startswith("초코 보호자님, 어서 오세요. 어제 초코와 산책하신")


def test_greeting_skips_old_and_finished(member: Member, db: Session):
    today = today_kst()
    _plan(db, member, "vet", today, status="done")
    _plan(db, member, "vet", today + timedelta(days=greeting.SCHEDULE_DAYS + 1))
    _note(db, member, "medication", "약", today - timedelta(days=greeting.MEDICATION_DAYS + 1))
    _note(db, member, "symptom", "기침", today - timedelta(days=greeting.SYMPTOM_DAYS + 1))
    assert _greeting(member) in replies.filled(greeting.HELLO, "초코")


def test_greeting_survives_a_broken_source(
    member: Member, db: Session, monkeypatch: pytest.MonkeyPatch
):
    def broken(*args: Any) -> None:
        raise LookupError

    _note(db, member, "medication", "약", today_kst())
    monkeypatch.setattr(greeting.schedules, "upcoming", broken)
    assert "오늘 초코의 투약을 기록하셨어요." in _greeting(member)


def test_greeting_appears_once_and_uses_only_my_pet(
    member: Member, new_member: Callable[..., Member], db: Session
):
    other = new_member()
    _note(db, other, "symptom", "남의 기록", today_kst())
    talk = member.talk()
    member.say(talk, "산책했어")
    items = member.get(f"/conversations/{talk}/messages").json()["items"]
    assert [item["role"] for item in items] == ["assistant", "user", "assistant"]
    assert "남의 기록" not in items[-1]["content"]


def test_greeting_is_not_repeated_in_a_row(member: Member):
    texts = [_greeting(member) for _ in range(8)]
    assert all(a != b for a, b in pairwise(texts))


# --- 받아주는 말 ---


def test_every_daily_situation_has_three_sentences():
    groups = [
        replies.WALK_TIMED,
        *replies.OPENINGS.values(),
        *replies.SUGGESTIONS.values(),
        *replies.TALK.values(),
        replies.GUIDES,
        greeting.HELLO,
        greeting.SCHEDULE,
        greeting.ACTIVITY_QUESTIONS,
    ]
    assert all(len(set(group)) >= 3 for group in groups)


def test_walk_reply_uses_only_what_was_said():
    text = record_reply([Saved("walk", time_of_day="evening")], "오늘 저녁에 40분 산책했어", "초코")
    assert "저녁에 40분이나" in text and "산책 이야기를 잘 남겨 뒀어요." in text
    plain = record_reply([Saved("walk")], "산책했어", "봄")
    assert "산책 이야기를 잘 남겨 뒀어요." in plain and not re.search(
        r"\d|(?:아침|오후|저녁)에", plain
    )
    twice = record_reply([Saved("walk"), Saved("walk")], "30분 산책하고 또 산책했어", "초코")
    assert "30분" not in twice


def test_replies_do_not_repeat_in_a_row():
    previous, openings = "", replies.filled(replies.OPENINGS["grooming"], "초코")
    for _ in range(30):
        text = record_reply([Saved("grooming")], "미용했어", "초코", previous=previous)
        opening = next(line for line in openings if text.startswith(line))
        assert opening not in previous
        previous = text


@pytest.mark.parametrize(
    ("saved", "text", "expected"),
    [
        (
            [Saved("symptom")],
            "기침을 두 번 했어",
            "건강 메모에 남겼어요. 걱정되면 동물병원에 상담해 주세요.",
        ),
        ([Saved("medication")], "약 먹였어", "건강 메모에 남겼어요."),
        (
            [Saved("walk")],
            "산책하다 다쳤어",
            "초코의 산책 이야기를 잘 남겨 뒀어요. 걱정되면 동물병원에 상담해 주세요.",
        ),
        (
            [Saved("vet")],
            "병원 다녀왔어",
            "병원에 다녀오시느라 애쓰셨어요. 초코의 병원 이야기를 잘 남겨 뒀어요.",
        ),
    ],
)
def test_health_replies_are_fixed(saved: list[Saved], text: str, expected: str):
    assert {record_reply(saved, text, "초코") for _ in range(10)} == {expected}


def test_question_replaces_the_suggestion():
    question = "산책은 얼마나 하고 오셨어요?"
    text = record_reply([Saved("walk"), Saved("weight", "4.5kg")], "", "초코", question=question)
    assert text.endswith(f"산책 이야기, 몸무게(4.5kg)를 잘 남겨 뒀어요. {question}")


def test_talk_reply_guides_in_two_sentences():
    for kind in replies.TALK:
        text = talk_reply(kind, "초코")
        assert text.startswith(replies.TALK[kind]) and "초코" in text


@pytest.mark.parametrize(
    ("text", "question"),
    [
        ("산책했어", "산책은 얼마나 하고 오셨어요?"),
        ("40분 산책했어", "산책은 어디로 다녀오셨어요?"),
        ("공원에서 산책했어", "산책은 얼마나 하고 오셨어요?"),
    ],
)
def test_follow_up_skips_what_was_said(text: str, question: str, member: Member):
    cards = member.say(member.talk(), text)["assistant_message"]["cards"]
    asked = [card["title"] for card in cards if card["kind"] == "follow_up"]
    assert asked in ([question], [])  # 추출기가 내용을 채웠으면 묻지 않는다.
    assert asked or "40분" in text
