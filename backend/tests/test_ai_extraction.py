"""#48 · FR-020/042/047, NFR-017/019. API-025부터 저장까지, 외부 HTTP만 모의."""

import json
from collections.abc import Iterator
from datetime import date
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.errors import AiUnavailableError
from app.ai.extraction import GPTRecordExtractor
from app.ai.provider import get_ai_services
from app.ai.schemas import RecordContext, RecordExtraction
from app.core.config import get_settings
from app.core.ids import uuid7
from app.feed.models import FeedPost
from app.health.models import HealthNote, WeightMeasurement
from app.main import app
from tests.conftest import Member


def _plan(*intents: str, tool: str = "extract_record") -> dict:
    return {
        "type": "function_call", "status": "completed", "name": tool,
        "arguments": json.dumps({"intents": intents}), "call_id": "call_demo",
    }


def _evidence(**fields: object) -> dict:
    data = {
        "activities": [], "weight": None, "health_notes": [], "tags": [], "needs_review": False, **fields,
    }
    return {
        "type": "message", "status": "completed",
        "content": [{"type": "output_text", "text": json.dumps(data, ensure_ascii=False)}],
    }


def _walk(phrase: str = "산책했어") -> list[dict]:
    return [{"activity_type": "walk", "title": "산책", "evidence": phrase}]


def _kinds(reply: dict) -> list[str]:
    return [item["kind"] for item in reply["assistant_message"]["cards"]]


def _rows(db: Session, model: type, member: Member) -> list:
    db.rollback()
    return list(db.scalars(select(model).where(model.pet_id == member.pet_id)))


class _Wire:
    def __init__(self) -> None:
        self.pending: list[dict | Exception] = []
        self.calls: list[dict] = []
        self.embeddings: list[list[str]] = []

    def send(self, request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.openai.com" and request.method == "POST"
        body = json.loads(request.content)
        if request.url.path == "/v1/embeddings":
            self.embeddings.append(body["input"])
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.1] * 1536}]})
        assert request.url.path == "/v1/responses"
        self.calls.append(body)
        assert self.pending, "예상하지 않은 모델 호출"
        output = self.pending.pop(0)
        if isinstance(output, Exception):
            raise output
        return httpx.Response(200, json={"status": "completed", "output": [output]})


@pytest.fixture
def wire(settings_env: pytest.MonkeyPatch) -> Iterator[_Wire]:
    mock = _Wire()
    old = app.dependency_overrides.copy()
    settings_env.setattr(httpx.HTTPTransport, "handle_request", lambda self, request: mock.send(request))
    settings_env.setenv("OPENAI_API_KEY", "offline-only")
    get_settings.cache_clear()
    get_ai_services.cache_clear()
    try:
        assert isinstance(get_ai_services().record_extractor, GPTRecordExtractor)
        yield mock
        assert not mock.pending
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(old)
        get_ai_services.cache_clear()
        get_settings.cache_clear()


def test_evidence_tags_and_model_scope(wire: _Wire) -> None:
    wire.pending += [
        _plan("activity", "weight"),
        _evidence(activities=_walk("어제 공원 산책했어"), tags=["공원", "산책", "산책"],
                  weight={"value": "4.5", "evidence": "몸무게 4.5kg"}),
    ]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="해피", species="dog")
    view = GPTRecordExtractor("offline-only").analyze("해피랑 어제 공원 산책했어, 몸무게 4.5kg", ctx)
    assert view.engine == "sequential"
    assert view.tags == ["공원", "산책"]
    assert view.record.activities[0].occurred_on == date(2026, 12, 20)
    assert view.record.weight.value == Decimal("4.5") and view.record.weight.unit == "kg"
    assert not view.record.weight.measured_on
    first, second = wire.calls
    assert first["model"] == "gpt-6-luna" and second["model"] == "gpt-5.4-mini"
    assert second["store"] is False and second["max_output_tokens"] <= 1600
    fmt = second["text"]["format"]
    assert fmt["type"] == "json_schema" and fmt["strict"]
    assert fmt["schema"]["additionalProperties"] is False
    assert set(fmt["schema"]["properties"]) == set(fmt["schema"]["required"])
    payload = json.loads(second["input"][0]["content"])
    assert "해피" not in payload["text"] and payload["permitted_fields"] == ["activities", "weight"]


@pytest.mark.parametrize(("intent", "text"), [
    ("schedule", "내일 산책할래"), ("out_of_scope", "진단해줘"),
    ("medical_document", "진료서 읽어줘"), ("album", "앨범 만들어줘"),
    ("photo_search", "사진 찾아줘"), ("photo_post", "사진 등록해줘"), ("unknown", "해줘"),
])
def test_deferred_intents_do_not_create_records(intent: str, text: str, wire: _Wire) -> None:
    tool = "ask_clarification" if intent == "unknown" else "route_request"
    wire.pending += [_plan(intent, tool=tool)]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="포도", species="dog")
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert view.questions and not view.record.model_dump(exclude_defaults=True)
    assert len(wire.calls) == 1


@pytest.mark.parametrize(("category", "text", "subject"), [
    ("food", "포도는 냉장고에 있어", "포도"), ("disease", "관절염 약 처방해줘", "관절염"),
])
def test_mention_or_prescription_is_not_a_rag_query(category: str, text: str, subject: str, wire: _Wire) -> None:
    wire.pending += [_plan(category, tool="route_request")]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="해피", species="cat")
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert not view.record.questions and not view.warning and view.questions


@pytest.mark.parametrize("text", ["사료 10g 줬어", "약물 용량 10g", "몸무게 목표 10kg"])
def test_numbers_unrelated_to_actual_weight(text: str, wire: _Wire) -> None:
    wire.pending += [_plan("weight"), _evidence(weight={"evidence": text, "value": "10"})]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="포도", species="cat")
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert not view.record.weight and view.questions


def test_name_and_number_are_not_a_confirmed_measurement(wire: _Wire) -> None:
    wire.pending += [_plan("weight"), _evidence(weight={"evidence": "반려동물 4.5", "value": "4.5"})]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="초코", species="cat")
    view = GPTRecordExtractor("offline-only").analyze("초코 4.5", ctx)
    assert view.record.weight.unit is None and view.questions
    assert all("초코" not in req["input"][0]["content"] for req in wire.calls)


@pytest.mark.parametrize("text", ["산책 안 했어", "산책했어?", "내일 산책할 거야", "지난주 산책했어"])
def test_quote_cannot_hide_nonfact_or_uncertain_date(text: str, wire: _Wire) -> None:
    wire.pending += [_plan("activity"), _evidence(activities=_walk("산책"))]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="포도", species="dog")
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert view.record.activities == []


@pytest.mark.parametrize("bad", [
    _evidence(activities=_walk(), tags=["무관한단어"]),
    _evidence(activities=_walk("어제 산책했어")),
    _evidence(activities=_walk(), owner_id="wrong"),
    _evidence(health_notes=[{"note_type": "other", "evidence": "산책했어"}]),
    {"type": "message", "content": [{"type": "refusal", "refusal": "test"}]},
])
def test_unpermitted_evidence_is_rejected(bad: dict, wire: _Wire) -> None:
    wire.pending += [_plan("activity"), bad]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="포도", species="cat")
    with pytest.raises(AiUnavailableError):
        GPTRecordExtractor("offline-only").extract("오늘 산책했어", ctx)


def test_composite_message_and_retry(member: Member, db: Session, wire: _Wire) -> None:
    wire.pending += [
        _plan("activity", "health_note", "weight"),
        _evidence(
            activities=[{"activity_type": "vet", "title": "병원", "evidence": "오늘 병원 다녀왔고"}],
            health_notes=[{"note_type": "symptom", "evidence": "기침했어"},
                          {"note_type": "medication", "evidence": "약 먹였어"}],
            weight={"value": "5200", "evidence": "몸무게 5200g"},
        ),
    ]
    talk, key = member.talk(), uuid7()
    text = "오늘 병원 다녀왔고 기침했어. 약 먹였어. 몸무게 5200g"
    reply = member.say(talk, text, key)
    assert _kinds(reply).count("saved") == 4
    assert member.say(talk, text, key) == reply and len(wire.calls) == 2
    assert [row.activity_type for row in _rows(db, Activity, member)] == ["vet"]
    assert len(_rows(db, FeedPost, member)) == 1
    assert {row.note_type for row in _rows(db, HealthNote, member)} == {"symptom", "medication"}
    assert [row.weight_kg for row in _rows(db, WeightMeasurement, member)] == [Decimal("5.20")]


def test_partial_save_then_unit_answer(member: Member, db: Session, wire: _Wire) -> None:
    wire.pending += [_plan("activity", "weight"),
                     _evidence(activities=_walk("산책했고"), weight={"evidence": "몸무게 4.5", "value": "4.5"})]
    talk = member.talk()
    reply = member.say(talk, "산책했고 몸무게 4.5")
    assert _kinds(reply) == ["saved", "question"] and reply["conversation_state"] == "awaiting_clarification"
    assert len(_rows(db, Activity, member)) == 1 and not _rows(db, WeightMeasurement, member)
    assert _kinds(member.say(talk, "kg")) == ["saved"]
    assert _rows(db, WeightMeasurement, member)[0].weight_kg == Decimal("4.50")
    assert len(wire.calls) == 2


def test_follow_up_updates_only_original_activity(member: Member, db: Session, wire: _Wire) -> None:
    wire.pending += [_plan("activity"), _evidence(activities=_walk())]
    talk = member.talk()
    assert _kinds(member.say(talk, "산책했어")) == ["saved", "follow_up"]
    assert _kinds(member.say(talk, "30분")) == ["saved"]
    assert [row.description for row in _rows(db, Activity, member)] == ["30분"]
    assert len(wire.calls) == 2


@pytest.mark.parametrize(("category", "subject", "text"), [
    ("food", "마늘", "마늘 먹어도 돼?"), ("disease", "관절염", "관절염이 뭐야?"),
])
def test_rag_only_sends_subject(category: str, subject: str, text: str, member: Member,
                               db: Session, wire: _Wire) -> None:
    wire.pending += [_plan(category, tool="route_request")]
    assert _kinds(member.say(member.talk(), text)) == ["answer"]
    assert wire.embeddings == [[subject]]
    assert not _rows(db, Activity, member) and not _rows(db, HealthNote, member)


@pytest.mark.parametrize(("text", "saved"), [("마늘을 먹었어", 1), ("마늘 먹은 것 같아", 0)])
def test_urgent_skips_gpt_and_separates_facts(text: str, saved: int, member: Member,
                                              db: Session, wire: _Wire) -> None:
    cards = _kinds(member.say(member.talk(), text))
    assert cards == ["saved"] * saved + ["warning"]
    assert wire.calls == [] and wire.embeddings == [["마늘"]]
    assert len(_rows(db, HealthNote, member)) == saved


@pytest.mark.parametrize(("text", "kg", "notes"), [
    ("포도를 먹었어. 몸무게 4.5kg이야", "4.50", 1),
    ("양파 먹은 것 같아. 몸무게 3000g이야", "3.00", 0),
])
def test_urgent_also_persists_distinct_weight(text: str, kg: str, notes: int, member: Member,
                                             db: Session, wire: _Wire) -> None:
    talk, key = member.talk(), uuid7()
    reply = member.say(talk, text, key)
    assert member.say(talk, text, key) == reply
    cards = _kinds(reply)
    assert cards.count("warning") == 1 and cards.count("saved") == 1 + notes
    assert [row.weight_kg for row in _rows(db, WeightMeasurement, member)] == [Decimal(kg)]
    assert len(_rows(db, HealthNote, member)) == notes and not wire.calls


def test_urgent_preserves_unrelated_activity_and_asks_unit(member: Member, db: Session, wire: _Wire) -> None:
    talk = member.talk()
    reply = member.say(talk, "마늘 먹은 것 같아. 산책했고 몸무게 4.5")
    assert sorted(_kinds(reply)) == ["question", "saved", "warning"]
    assert reply["conversation_state"] == "awaiting_clarification"
    assert [a.activity_type for a in _rows(db, Activity, member)] == ["walk"]
    assert not _rows(db, HealthNote, member) and not _rows(db, WeightMeasurement, member)
    assert _kinds(member.say(talk, "kg")) == ["saved"]
    assert [w.weight_kg for w in _rows(db, WeightMeasurement, member)] == [Decimal("4.50")]
    assert not wire.calls and wire.embeddings == [["마늘"]]


@pytest.mark.parametrize("text", [
    "포도 10g 먹었어", "포도를 먹었어. 사료 20g", "마늘 먹은 것 같아. 간식 15g",
    "포도를 먹었어. 4.5kg이야", "포도를 먹었어. 산책 안 했어",
    "포도를 먹었어. 몸무게 목표 5kg이야", "포도를 먹었어. 내일 병원 예약",
])
def test_urgent_never_converts_food_quantity_or_uncertainty_to_fact(text: str, wire: _Wire) -> None:
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="초코", species="dog")
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert not wire.calls and view.warning and view.engine == "local"
    assert not view.record.weight and not view.record.activities


def test_urgent_preserves_other_explicit_health_facts(wire: _Wire) -> None:
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="초코", species="dog")
    text = "포도 먹은 것 같아. 병원 다녀왔고 기침했어. 약 먹였어"
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert view.warning and not wire.calls
    assert [a.activity_type for a in view.record.activities] == ["vet"]
    assert {note.note_type for note in view.record.health_notes} == {"symptom", "medication"}


@pytest.mark.parametrize("text", ["포도가 간식을 먹었어", "마늘 안 먹었어", "마늘 먹었다면 어떻게 해?"])
def test_food_name_and_hypothesis_do_not_trigger_warning(text: str, wire: _Wire) -> None:
    wire.pending += [_plan("unknown", tool="ask_clarification")]
    ctx = RecordContext(today=date(2026, 12, 21), pet_name="포도", species="dog")
    view = GPTRecordExtractor("offline-only").analyze(text, ctx)
    assert not view.warning and not view.record.health_notes


@pytest.mark.parametrize(("failure", "code"), [
    (httpx.ReadTimeout("raw-upstream"), 504),
    (_evidence(weight={"evidence": "몸무게 4.5kg", "value": "9"}), 503),
])
def test_model_failure_rolls_back(failure: dict | Exception, code: int, member: Member,
                                  db: Session, wire: _Wire) -> None:
    wire.pending += [_plan("weight"), failure]
    path = f"/conversations/{member.talk()}/messages"
    result = member.post(path, {"content": "몸무게 4.5kg", "input_source": "text"})
    assert result.status_code == code and "raw-upstream" not in result.text
    assert not _rows(db, WeightMeasurement, member) and member.get(path).json()["items"] == []


def test_no_key_keeps_team_fake_policy(wire: _Wire, settings_env: pytest.MonkeyPatch) -> None:
    settings_env.delenv("OPENAI_API_KEY")
    get_settings.cache_clear()
    get_ai_services.cache_clear()
    ai = get_ai_services()
    assert not isinstance(ai.record_extractor, GPTRecordExtractor)
    reply = ai.record_extractor.extract("산책했어", _context())
    assert len(reply.activities) == 1 and not wire.calls


def _context() -> RecordContext:
    return RecordContext(today=date(2026, 12, 21), pet_name="나비", species="dog")


def test_public_model_has_no_extra_schedule_fields(wire: _Wire) -> None:
    wire.pending += [
        _plan("activity", "schedule", "weight"),
        _evidence(activities=_walk(), weight={"value": "4.6", "evidence": "몸무게 4.6kg"}),
    ]
    report = get_ai_services().record_extractor.analyze("산책했어. 몸무게 4.6kg. 내일 병원 예약", _context())
    assert isinstance(report.record, RecordExtraction)
    assert set(report.record.model_dump()) == {
        "activities", "health_notes", "weight", "questions", "answers_open_question"
    }
    assert len(report.record.activities) == 1 and report.record.weight.unit == "kg"
    assert len(report.questions) == 1 and "일정" in report.questions[0]
    assert len(wire.calls) == 2


@pytest.mark.parametrize("text,expected", [
    ("친구 강아지가 병원에 갔어", []),
    ("오늘 병원에 갔어. 병은 아니었어", ["vet"]),
    ("다른 고양이가 병원에 갔어. 우리 고양이는 집에 있었어", []),
    ("병원에 갔어?", []),
    ("병원에 가야 해서 다녀왔어", ["vet"]),
    ("병원에 간 적이 없는데", []),
    ("병원에 갔어. 정정, 병원 안 갔어", []),
])
def test_vet_claim_is_independently_checked(text: str, expected: list[str], wire: _Wire) -> None:
    wire.pending += [_plan("activity"), _evidence(activities=[{
        "activity_type": "vet", "title": "병원", "evidence": text.split(".")[0],
    }])]
    report = get_ai_services().record_extractor.extract(text, _context())
    assert [a.activity_type for a in report.activities] == expected
    assert len(wire.calls) == 2


@pytest.mark.parametrize("text,subjects,notes", [
    ("포도와 양파를 먹었어", ("포도", "양파"), 2),
    ("포도, 초콜릿 먹었어", ("포도", "초콜릿"), 2),
    ("초콜릿, 양파, 마늘 먹었어", ("초콜릿", "양파", "마늘"), 3),
    ("포도 그리고 초콜릿 먹었어", ("포도", "초콜릿"), 2),
    ("포도,초콜렛, 그리고 초콜릿을 먹었어", ("포도", "초콜릿"), 2),
    ("양파，마늘과 포도를 삼켰어", ("양파", "마늘", "포도"), 3),
    ("포도·양파 및 마늘 먹었어", ("포도", "양파", "마늘"), 3),
    ("포도 두 알, 초콜릿 1조각, 마늘 한 쪽 먹었어", ("포도", "초콜릿", "마늘"), 3),
    ("포도 10g 그리고 양파 먹었어", ("포도", "양파"), 2),
    ("마카다미아, 마늘 먹었어", ("마카다미아", "마늘"), 2),
    ("아마 마카다미아, 마늘 먹었어", ("마카다미아", "마늘"), 0),
    ("포도、초콜릿 또 양파 먹었어", ("포도", "초콜릿", "양파"), 3),
    ("포도/초콜릿 먹었어", ("포도", "초콜릿"), 2),
    ("포도, 초콜릿 말고 마늘 먹었어", ("마늘",), 1),
    ("포도, 초콜릿 먹었어. 정정, 포도는 안 먹었어", ("초콜릿",), 1),
    ("건포도랑 양파, 마늘 먹은 것 같아", ("건포도", "양파", "마늘"), 0),
    ("포도는 안 먹었고, 초콜릿만 먹었어", ("초콜릿",), 1),
    ("포도, 초콜릿만 먹었어", ("초콜릿",), 1),
    ("포도, 양파는 안 먹고 마늘을 먹었어", ("마늘",), 1),
    ("포도 먹었고, 양파, 마늘은 먹지 않았어", ("포도",), 1),
    ("포도. 초콜릿 먹었어", ("초콜릿",), 1),
    ("옆집 개가 포도, 양파 먹었고 우리 개가 마늘을 먹었어", ("마늘",), 1),
    ("포도와 포도를 먹었어", ("포도",), 1),
    ("오늘 초콜렛과 초콜릿을 먹은 듯해", ("초콜릿",), 0),
    ("우리 개가 마늘을 삼켰을지도 몰라", ("마늘",), 0),
    ("다른 고양이가 포도 먹었고 우리 고양이가 마늘을 먹었어", ("마늘",), 1),
])
def test_distinct_risk_subjects(text: str, subjects: tuple[str, ...], notes: int, wire: _Wire) -> None:
    report = get_ai_services().record_extractor.analyze(text, _context())
    assert report.subjects == subjects and report.warning
    assert tuple(q.subject for q in report.record.questions if q.ate) == subjects
    assert len(report.record.health_notes) == notes and not wire.calls and not wire.embeddings


@pytest.mark.parametrize("text", [
    "친구네 강아지가 포도 먹었어",
    "내가 마늘을 먹었어",
    "‘포도를 먹었어’라는 예문을 읽었어",
    "포도 먹었다면 어떻게 돼?",
    "설마 양파를 먹는다면 위험해?",
    "마늘을 먹었어. 아니 마늘을 안 먹었어.",
    "포도 안 먹었고 양파는 먹지 않았어",
    "포도, 초콜릿 안 먹었어",
    "포도 그리고 초콜릿 먹지 않았어",
    "포도, 양파, 마늘 먹어도 돼?",
    "포도, 초콜릿을 먹었다면 어떻게 돼?",
    "포도, 초콜릿은 내가 먹었어",
    "다른 강아지가 포도, 초콜릿 먹었어",
    "포도, 양파, 마늘 사 왔어",
])
def test_do_not_treat_non_events_as_ingestion(text: str) -> None:
    from app.ai.extraction.safety import examine

    assert not examine(text, _context().pet_name).findings


def test_date_time_dedup_and_bounds(wire: _Wire) -> None:
    phrase = "어제 오후 3시 20분 산책했어"
    wire.pending += [
        _plan("activity"), _evidence(activities=_walk(phrase) * 2, tags=["산책", "산책"])
    ]
    result = get_ai_services().record_extractor.analyze(phrase, _context())
    activity, = result.record.activities
    assert activity.occurred_on == date(2026, 12, 20)
    assert activity.occurred_time.isoformat() == "15:20:00" and activity.time_of_day == "afternoon"
    assert result.tags == ["산책"]


def test_multi_activity_and_unsupported_schedule(wire: _Wire) -> None:
    wire.pending += [_plan("activity", "schedule"), _evidence(
        activities=[*_walk(), {"activity_type": "vet", "title": "병원", "evidence": "병원 갔어"}]
    )]
    result = get_ai_services().record_extractor.extract("산책했어. 병원 갔어. 내일 또 예약", _context())
    assert [row.activity_type for row in result.activities] == ["walk", "vet"]
    assert len(wire.calls) == 2


@pytest.mark.parametrize("text", ["병원에 갔어. 아니 병원에 안 갔어", "병원에 갔어. 아니, 병원에 안 갔어"])
def test_immediate_correction_skips_both_calls_and_rejects_a_stale_candidate(
    text: str, wire: _Wire
) -> None:
    from app.ai.extraction.facts import ground
    from app.ai.schemas import ExtractedActivity

    extracted = get_ai_services().record_extractor.extract(text, _context())
    assert not extracted.activities and not wire.calls
    stale = RecordExtraction(activities=[ExtractedActivity(title="병원", activity_type="vet")])
    assert ground(stale, text, _context().pet_name, _context().today, actual_foods=set())
    assert not stale.activities

@pytest.mark.parametrize(("text", "expected"), [
    ("병원에 갔어. 아냐, 다시 말할게. 병원엔 안 갔어.", []),
    ("병원에 갔어. 정정합니다. 병원에 가지는 않았어요", []),
    ("병원에 갔어. 아니요. 정확하게 얘기하자면, 병원은 안 갔어요.", []),
    ("병원에 갔어. 아냐, 다시 말할게. 다른 강아지는 병원에 안 갔어.", ["vet"]),
    ("병원에 갔어. 아냐, 다시 말할게. 어제는 병원에 안 갔어.", ["vet"]),
    ("병원에 갔어. 정정할게. 병이 아니었다고 했어.", ["vet"]),
    ("병원에 갔어. 산책했어. 정정할게. 병원엔 안 갔어", ["walk"]),
    ("병원에 갔어. 산책했어. 정정할게. 산책은 안 했어", ["vet"]),
])
def test_correction_targets_the_named_event(
    text: str, expected: list[str], wire: _Wire
) -> None:
    candidates = [{"activity_type": "vet", "title": "병원", "evidence": "병원에 갔어"}]
    if "산책" in text:
        candidates += _walk()
    wire.pending += [_plan("activity"), _evidence(activities=candidates)]
    result = GPTRecordExtractor("offline-only").extract(text, _context())
    assert [a.activity_type for a in result.activities] == expected


@pytest.mark.parametrize("external", [True, False])
def test_retracted_visit_cannot_reach_a_feed_post(
    external: bool, member: Member, db: Session, wire: _Wire, settings_env: pytest.MonkeyPatch
) -> None:
    if external:
        wire.pending += [_plan("activity"), _evidence(activities=[
            {"activity_type": "vet", "title": "병원", "evidence": "병원에 갔어"},
        ])]
    else:
        settings_env.delenv("OPENAI_API_KEY")
        get_settings.cache_clear()
        get_ai_services.cache_clear()
    reply = member.say(member.talk(), "병원에 갔어. 아냐, 다시 말할게. 병원엔 안 갔어.")
    assert "saved" not in _kinds(reply)
    assert not _rows(db, Activity, member) and not _rows(db, FeedPost, member)
    assert len(wire.calls) == (2 if external else 0)

@pytest.mark.parametrize(("source", "expected"), [
    ("병원에 다녀왔어. 아니, 병원에는 안 갔어", []),
    ("다른 고양이가 병원에 갔어", []),
    ("내일 미용 예약", []),
    ("병원에 다녀왔어. 진단 결과는 없었어", ["vet"]),
    ("병원에 다녀왔어. 산책했어. 아니 산책은 안 했어", ["vet"]),
])
def test_legacy_record_only_provider_does_not_invent_an_event(source: str, expected: list[str]) -> None:
    from app.ai.fakes import FakeRecordExtractor
    from app.ai.provider import _VerifiedRecords

    result = _VerifiedRecords(FakeRecordExtractor()).extract(source, _context())
    assert [row.activity_type for row in result.activities] == expected

@pytest.mark.parametrize("text", [
    "우리 강아지는 동물병원에 가지 않았습니다.", "오늘 산책을 하지 않았어요",
    "어제 구토가 없었어.", "강아지는 기침이 없었음",
    "미용을 받지도 않았어요", "어제는 우리 고양이가 설사가 전혀 없었어요",
])
def test_single_negative_report_stops_before_both_models(text: str, wire: _Wire) -> None:
    result = get_ai_services().record_extractor.analyze(text, _context())
    assert result.intents == ["no_record"] and not result.warning
    assert not result.record.model_dump(exclude_defaults=True) and not wire.calls


@pytest.mark.parametrize("text", [
    "기침이 없었어?", "오늘 기침이 없었는데 지금은 토했어", "기침이 없었다는 말이 아니야",
    "포도를 안 먹은 건 아니야", "오늘 병원에 가지 않았어요. 내일은 갈 거야",
    "옆집 강아지는 구토가 없었어. 우리 강아지는 열이 있어.",
    "병원 가지 않았다고 하니?", "기침도 없었다고 적어줄 수 있을까?",
])
def test_denial_never_drops_another_clause(text: str) -> None:
    from app.ai.extraction import local_answer

    reply = local_answer(text, _context())
    assert reply is None or reply.warning


@pytest.mark.parametrize("text", [
    "병원에 안 갔는데 방금 갔다", "동물병원엔 못 갔지만 결국 다녀왔어",
])
def test_earlier_denial_and_now_completed_needs_a_quote_for_both_parts(text: str, wire: _Wire) -> None:
    wire.pending += [_plan("activity"), _evidence(activities=[
        {"activity_type": "vet", "title": "병원", "evidence": text},
    ])]
    out = get_ai_services().record_extractor.extract(text, _context())
    assert [a.activity_type for a in out.activities] == ["vet"] and len(wire.calls) == 2


def test_only_the_current_pets_positive_symptom_is_retained(wire: _Wire) -> None:
    text = "옆집 강아지는 기침이 없었어. 우리 강아지는 구토했어."
    wire.pending += [_plan("health_note"), _evidence(health_notes=[
        {"note_type": "symptom", "evidence": "구토했어"},
    ])]
    out = get_ai_services().record_extractor.extract(text, _context())
    assert len(out.health_notes) == 1 and "구토" in out.health_notes[0].content
    assert "기침" not in out.health_notes[0].content


@pytest.mark.parametrize(("text", "subjects", "actual"), [
    ("우리 강아지가 포도를 먹지 않은 줄 알았으나 확인해 보니 먹었어.", ["포도"], ["포도"]),
    ("양파를 안 먹은 줄 알았는데 먹었을 수도 있어", ["양파"], []),
    ("마늘을 삼키지 않은 줄 알았지만 삼켰나 봐요", ["마늘"], []),
    ("포도를 먹지 않은 줄 알았는데 먹지 않았어", [], []),
    ("포도를 안 먹은 줄 알았는데 사료를 먹었어", [], []),
    ("포도를 안 먹은 줄 알았는데 옆집 강아지가 먹었어", [], []),
    ("포도를 먹지 않은 줄 알았는데 실제로는 양파를 먹었어요", ["양파"], ["양파"]),
])
def test_new_food_evidence_after_uncertain_prior_negation(
    text: str, subjects: list[str], actual: list[str]
) -> None:
    from app.ai.extraction.safety import examine

    exam = examine(text, "나비")
    assert [hit.subject for hit in exam.findings] == subjects
    assert [hit.subject for hit in exam.findings if hit.level == "actual"] == actual


@pytest.mark.parametrize(("text", "expected"), [
    ("일반적인 강아지 당뇨 증상은 뭐야? 우리 아이는 진단해 줘.", "당뇨"),
    ("내 고양이 약을 처방해 줘. 일반적인 양파 위험을 알려줘.", "양파"),
    ("강아지 당뇨라면 약을 처방해 줘.", None),
    ("우리 강아지 당뇨 증상일까? 진단해 줘.", None),
    ("개인 약을 처방해줘. 강아지 당뇨 증상은? 고양이 당뇨 증상은?", None),
])
def test_only_a_separate_general_question_may_be_retrieved(text: str, expected: str | None) -> None:
    from app.ai.extraction import questions

    asked = questions(text, ["food", "disease", "out_of_scope"])
    assert [item.subject for item in asked] == ([expected] if expected else [])


@pytest.mark.parametrize(("text", "expected"), [
    ("우리 강아지가 포도를 먹었는지 안 먹었는지 모르겠어", {"포도": "suspected"}),
    ("키우는 고양이가 마늘을 삼켰는지 안 삼켰는지 몰라", {"마늘": "suspected"}),
    ("양파를 안 먹었는지 먹었는지 확실하지 않아", {"양파": "suspected"}),
    ("건포도를 섭취했는지 섭취하지 않았는지 궁금해", {"건포도": "suspected"}),
    ("포도를 먹은 건지 안 먹은 건지 헷갈려", {"포도": "suspected"}),
    ("초콜릿을 먹었는지 먹지 않았는지 몰라", {"초콜릿": "suspected"}),
    ("양파를 핥았는지 핥지 않았는지 모르겠어", {"양파": "suspected"}),
    ("우리 강아지가 포도를 먹은 줄 알았는데 다시 보니 안 먹었어", {}),
    ("마늘을 삼킨 줄 알았지만 직접 확인하니 삼키지 않았어요", {}),
    ("양파를 먹은 줄 알았는데 확인하니 이미 먹었어요", {"양파": "actual"}),
    ("포도를 안 먹은 줄 알았는데 다시 보니 먹은 것 같아", {"포도": "suspected"}),
    ("포도를 먹은 줄 알았는데 사료를 안 먹었어", {"포도": "suspected"}),
    ("양파를 먹은 줄 알았는데 옆집 강아지가 양파를 안 먹었어", {"양파": "suspected"}),
    ("마늘을 삼킨 줄 알았는데 내가 먹지 않았어", {"마늘": "suspected"}),
    ("어제 포도 먹은 줄 알았는데 오늘은 포도를 안 먹었어", {"포도": "suspected"}),
    ("포도와 양파를 먹은 줄 알았는데 포도는 먹지 않았어", {"양파": "suspected"}),
    ("아침에 포도를 먹었고 저녁에 포도를 먹은 줄 알았는데 사실은 안 먹었어", {"포도": "actual"}),
    ("마늘을 먹었고 포도는 먹은 줄 알았는데 다시 보니 포도를 안 먹었어", {"마늘": "actual"}),
    ("포도를 먹은 줄 알았는데 먹지 않았어. 이후 포도를 먹었어", {"포도": "actual"}),
    ("마늘을 먹었는지 양파를 안 먹었는지 모르겠어", {"마늘": "suspected"}),
    ("다른 강아지가 양파를 먹었는지 안 먹었는지 몰라", {}),
    ("'포도를 먹었는지 안 먹었는지 몰라'라고 적었어", {}),
])
def test_tentative_intake_is_bound_to_one_subject_and_event(text: str, expected: dict[str, str]) -> None:
    from app.ai.extraction.safety import examine

    assert {hit.subject: hit.level for hit in examine(text, "초코").findings} == expected


@pytest.mark.parametrize(("text", "warnings"), [
    ("우리 강아지가 포도를 먹었는지 안 먹었는지 모르겠어", 1),
    ("우리 강아지가 포도를 먹은 줄 알았는데 다시 보니 안 먹었어", 0),
])
def test_tentative_intake_never_invents_a_record(
    text: str, warnings: int, member: Member, db: Session, wire: _Wire
) -> None:
    talk, key = member.talk(), uuid7()
    response = member.say(talk, text, key)
    assert member.say(talk, text, key) == response
    assert _kinds(response).count("warning") == warnings
    assert not wire.calls and len(wire.embeddings) == warnings  # 순수판의 기존 검색만 허용
    assert not _rows(db, HealthNote, member) and not _rows(db, Activity, member)


def test_intake_correction_does_not_drop_a_separate_activity(wire: _Wire) -> None:
    text = "우리 강아지는 포도를 먹은 줄 알았는데 안 먹었어. 방금 산책했어."
    wire.pending += [_plan("activity"), _evidence(activities=[
        {"activity_type": "walk", "title": "산책", "evidence": "방금 산책했어"},
    ])]
    out = get_ai_services().record_extractor.extract(text, _context())
    assert not out.health_notes and [row.activity_type for row in out.activities] == ["walk"]
