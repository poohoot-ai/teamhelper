"""챗봇 기록 저장, 되묻기, 후속 질문, 접근 제한 테스트."""

import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.errors import AiTimeoutError
from app.ai.fakes import fake_ai_services
from app.ai.provider import get_ai_services
from app.chat import service
from app.chat.models import Conversation, Message
from app.core.clock import today_kst
from app.core.ids import uuid7
from app.feed.models import FeedPost
from app.health.models import HealthNote, WeightMeasurement
from app.main import app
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
    assert member.get(path).json()["items"] == []
    del app.dependency_overrides[get_ai_services]
    assert member.post(path, body, key).status_code == 200
    assert len(_rows(db, Activity, member)) == 1


# --- 대화와 접근 제한 ---


def test_messages_are_paged_newest_first(member: Member):
    talk = member.talk()
    for text in ("산책했어", "기침했어", "안녕"):
        member.say(talk, text)
    seen, cursor = [], None
    for _ in range(3):
        params = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        page = member.get(f"/conversations/{talk}/messages", **params).json()
        seen += page["items"]
        cursor = page["next_cursor"]
    assert cursor is None
    assert [item["role"] for item in seen] == ["assistant", "user"] * 3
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
    assert db.scalar(select(func.count()).where(Message.conversation_id == talk)) == 0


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


@pytest.mark.parametrize(("text", "marker"), [
    ("그걸 해 줘.", "알려"),
    ("내일 병원에 갈 거야", "일정"),
    ("사진 찾아줘", "지원"),
    ("앨범 만들어줘", "지원"),
    ("안녕", "일반 정보"),
    ("증상을 진단해 줘", "수의사"),
    ("우리 개가 그 병이야?", "수의사"),
    ("초코가 슬개골 탈구야?", "수의사"),
    ("처방해 줘", "수의사"),
])
def test_non_record_branches(text: str, marker: str, member: Member, db: Session) -> None:
    result = member.say(member.talk(), text)
    assert marker in result["assistant_message"]["content"]
    assert _kinds(result) == ["notice"]
    for model in (Activity, FeedPost, HealthNote, WeightMeasurement):
        assert not _rows(db, model, member)


def test_one_analysis_shared_for_a_compound_request(
    member: Member, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.ai.fakes import FakeIntentClassifier

    original = FakeIntentClassifier.plan
    classifications: list[bool] = []

    def count(*args: object, **kwargs: object) -> object:
        classifications.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(FakeIntentClassifier, "plan", count)
    talk, key = member.talk(), uuid7()
    text = "병원 다녀왔고 몸무게 4.5kg"
    first = member.say(talk, text, key)
    assert member.say(talk, text, key) == first
    assert len(classifications) == 1 and _kinds(first).count("saved") == 2
    assert [item.activity_type for item in _rows(db, Activity, member)] == ["vet"]
    assert [item.weight_kg for item in _rows(db, WeightMeasurement, member)] == [Decimal("4.50")]


def test_knowledge_only_does_not_create_an_activity(member: Member, db: Session) -> None:
    answer = member.say(member.talk(), "포도 먹어도 돼?")
    assert _kinds(answer) == ["answer"]
    for model in (Activity, FeedPost, HealthNote, WeightMeasurement):
        assert not _rows(db, model, member)


@pytest.mark.parametrize(("text", "walks", "limited"), [
    ("날씨 좋아서 산책했어", 1, False),
    ("우리 강아지 산책했어. 피부염이야", 1, True),
    ("산책했는데 약 추천해줘", 1, True),
    ("산책 안 했어. 약 추천해줘", 0, True),
    ("다른 강아지가 산책했어. 약 추천해줘", 0, True),
    ("날씨가 좋아도 산책 안 했어", 0, False),
    ("날씨 알려줘", 0, True),
    ("내일 날씨 알려줘", 0, True),
    ("산책했어. 내일 날씨 알려줘", 1, True),
    ("기침 진단해 줘", 0, True),
    ("산책했어. 기침 약 4g 처방해줘", 1, True),
])
def test_mixed_mock_records_keep_independent_restrictions(
    text: str, walks: int, limited: bool, member: Member, db: Session,
) -> None:
    reply = member.say(member.talk(), text)
    assert [row.activity_type for row in _rows(db, Activity, member)] == ["walk"] * walks
    assert len(_rows(db, FeedPost, member)) == walks
    assert not _rows(db, HealthNote, member)
    assert not _rows(db, WeightMeasurement, member)
    assert "일정" not in reply["assistant_message"]["content"]
    assert _kinds(reply).count("saved") == walks
    assert ("수의사" in reply["assistant_message"]["content"]) == limited


@pytest.mark.parametrize(("text", "intents", "remaining"), [
    ("피드에 올려줘", ["photo_post"], ""),
    ("우리 초코 귀엽지", None, ""),
    ("피드에 올려줘. 내일 병원 예약해 줘", ["photo_post", "schedule"], "일정"),
    ("피드에 올려줘. 진단서도 처리해줘", ["photo_post", "medical_document"], "진료 문서"),
])
def test_upload_keeps_only_independent_notices(
    text: str, intents: list[str] | None, remaining: str, member: Member, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.ai.extraction import GPTRecordExtractor
    from app.ai.intent import Plan, Planner
    from tests.test_feed import PARK, _upload

    if intents:
        monkeypatch.setattr(Planner, "from_input", lambda *_: Plan("route_request", intents))
        ai = replace(fake_ai_services(), record_extractor=GPTRecordExtractor("unused"))
        monkeypatch.setitem(app.dependency_overrides, get_ai_services, lambda: ai)
    upload = _upload(member, [PARK])
    assert upload.status_code == 202
    body = {"content": text, "input_source": "text", "photo_upload_id": upload.json()["id"]}
    result = member.post(f"/conversations/{member.talk()}/messages", body)
    assert result.status_code == 200
    reply = result.json()
    assert _kinds(reply) == ["photo_review"] + (["notice"] if remaining else [])
    assert remaining in reply["assistant_message"]["content"]
    if intents == ["photo_post"]:
        plain = member.say(member.talk(), text)
        assert _kinds(plain) == ["notice"]
        assert "첨부" in plain["assistant_message"]["content"]
