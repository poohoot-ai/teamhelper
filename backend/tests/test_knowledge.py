"""챗봇의 음식·질병 안내와 섭취 경고 (RAG) 테스트."""

from collections.abc import Iterator, Sequence
from dataclasses import replace
from datetime import date

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.errors import AiUnavailableError
from app.ai.fakes import FakeEmbedder, fake_ai_services
from app.ai.provider import get_ai_services
from app.chat.models import GuidanceEvent
from app.health.models import HealthNote, WeightMeasurement
from app.knowledge.models import KnowledgeChunk, KnowledgeDocument
from app.main import app
from tests.conftest import Member

_embedder = FakeEmbedder()


@pytest.fixture(autouse=True)
def _clean_knowledge(db: Session) -> Iterator[None]:
    yield
    db.rollback()
    db.execute(delete(KnowledgeDocument))
    db.commit()


def _add(
    db: Session,
    subject: str,
    *,
    species: str = "dog",
    reviewed: bool = True,
    aliases: Sequence[str] = (),
    vector_text: str | None = None,
) -> KnowledgeDocument:
    document = KnowledgeDocument(
        doc_key=f"food-{subject}-{species}-{reviewed}",
        category="food",
        species=species,
        subject=subject,
        aliases=list(aliases),
        title=f"[시험] {subject} 자료",
        source_org="시험 기관",
        source_url="https://example.com/test",
        license_note="시험용",
        source_updated_on=date(2026, 1, 1),
        review_status="reviewed" if reviewed else "pending",
        reviewed_by="시험" if reviewed else None,
        reviewed_on=date(2026, 1, 2) if reviewed else None,
    )
    db.add(document)
    db.flush()
    content = f"{subject} 시험용 문구입니다."
    db.add(
        KnowledgeChunk(
            document_id=document.id,
            chunk_index=0,
            content=content,
            embedding=_embedder.embed([vector_text or content])[0],
            embedding_model="fake",
        )
    )
    db.commit()
    return document


def _cards(reply: dict) -> list[dict]:
    return reply["assistant_message"]["cards"]


def _events(db: Session, member: Member) -> list[GuidanceEvent]:
    db.expire_all()
    return list(db.scalars(select(GuidanceEvent).where(GuidanceEvent.pet_id == member.pet_id)))


def _count(db: Session, model: type, member: Member) -> int:
    db.expire_all()
    return len(db.scalars(select(model).where(model.pet_id == member.pet_id)).all())


def test_question_gets_an_answer_with_sources_and_saves_no_record(member: Member, db: Session):
    _add(db, "포도")
    reply = member.say(member.talk(), "강아지가 포도 먹어도 돼?")
    [card] = _cards(reply)
    assert card["kind"] == "answer" and "포도 시험용 문구" in card["body"]
    assert {"label": "기준일", "value": "2026-01-01", "badge": None} in card["details"]
    assert reply["assistant_message"]["sources"] == [
        {
            "title": "[시험] 포도 자료",
            "source_org": "시험 기관",
            "source_url": "https://example.com/test",
            "source_updated_on": "2026-01-01",
        }
    ]
    assert _count(db, HealthNote, member) == _count(db, Activity, member) == 0
    [event] = _events(db, member)
    assert (event.event_type, event.evidence_status, event.dedupe_key) == (
        "food_answer",
        "found",
        None,
    )


def test_sources_are_kept_in_message_history(member: Member, db: Session):
    _add(db, "양파")
    talk = member.talk()
    member.say(talk, "양파 먹어도 돼?")
    answer = member.get(f"/conversations/{talk}/messages").json()["items"][0]
    assert answer["role"] == "assistant" and answer["sources"][0]["title"] == "[시험] 양파 자료"


def test_unreviewed_and_other_species_documents_are_not_used(member: Member, db: Session):
    _add(db, "포도", reviewed=False)
    _add(db, "포도", species="cat")
    reply = member.say(member.talk(), "포도 먹어도 돼?")
    [card] = _cards(reply)
    assert card["kind"] == "answer" and "확인된 자료가 없어요" in card["title"]
    assert reply["assistant_message"]["sources"] == []
    assert _events(db, member)[0].evidence_status == "not_found"


def test_alias_and_close_vectors_are_found_but_far_ones_are_not(member: Member, db: Session):
    _add(db, "건포도", aliases=["포도"])
    _add(db, "청포도 주스", vector_text="포도")
    _add(db, "산책 간식", vector_text="산책길 간식 고르기")
    reply = member.say(member.talk(), "포도 먹어도 돼?")
    titles = [source["title"] for source in reply["assistant_message"]["sources"]]
    assert titles == ["[시험] 건포도 자료", "[시험] 청포도 주스 자료"]


def test_eating_warns_once_per_day_and_keeps_the_record(member: Member, db: Session):
    _add(db, "초콜릿")
    talk = member.talk()
    first = member.say(talk, "초코가 초콜릿을 먹었어")
    saved, card = _cards(first)  # 먹었다는 말은 건강 메모로 저장하고 경고한다.
    assert saved["kind"] == "saved" and card["kind"] == "warning"
    assert "동물병원" in card["title"]
    assert first["assistant_message"]["sources"][0]["title"] == "[시험] 초콜릿 자료"
    assert _count(db, HealthNote, member) == 1

    again = member.say(talk, "초콜릿 먹었어")
    assert [card["kind"] for card in _cards(again)] == ["saved", "notice"]
    assert "동물병원" in _cards(again)[1]["body"]
    assert [event.event_type for event in _events(db, member)] == ["food_warning"]


def test_search_failure_still_warns_and_saves_records(member: Member, db: Session):
    class Broken:
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            raise AiUnavailableError

    app.dependency_overrides[get_ai_services] = lambda: replace(
        fake_ai_services(), embedder=Broken()
    )
    try:
        warned = member.say(member.talk(), "산책했는데 포도 먹었어")
        asked = member.say(member.talk(), "포도 먹어도 돼?")
    finally:
        del app.dependency_overrides[get_ai_services]

    assert {card["kind"] for card in _cards(warned)} >= {"saved", "warning"}
    assert _count(db, Activity, member) == 1
    assert [card["kind"] for card in _cards(asked)] == ["notice"]
    assert {event.evidence_status for event in _events(db, member)} == {"error"}


@pytest.mark.parametrize(("text", "foods", "notes"), [
    ("포도랑 초콜릿 먹었어", ["포도", "초콜릿"], 2),
    ("마늘이랑 포도와 초콜렛과 초콜릿을 먹었어", ["마늘", "포도", "초콜릿"], 3),
    ("양파랑 포도 먹은 것 같아", ["양파", "포도"], 0),
    ("포도는 안 먹었고 초콜릿만 먹었어", ["초콜릿"], 1),
    ("옆집 개가 포도를 먹었고 우리 개가 마늘을 먹었어", ["마늘"], 1),
])
def test_each_ingested_or_suspected_food_warns_once(
    member: Member, db: Session, text: str, foods: list[str], notes: int,
) -> None:
    talk = member.talk()
    warnings = [card for card in _cards(member.say(talk, text)) if card["kind"] == "warning"]
    assert [card["details"][0]["value"] for card in warnings] == foods
    assert _count(db, HealthNote, member) == notes
    # 이슈 216에서는 팀의 같은 날·같은 음식 중복 제한을 바꾸지 않는다.
    assert all(card["kind"] != "warning" for card in _cards(member.say(talk, text)))
    assert len(_events(db, member)) == len(foods)


def test_each_food_question_gets_its_own_reference_without_an_intake(member: Member, db: Session) -> None:
    for food in ("포도", "초콜릿"):
        _add(db, food)
    reply = member.say(member.talk(), "포도랑 초콜릿 먹어도 돼?")
    assert [card["kind"] for card in _cards(reply)] == ["answer", "answer"]
    assert [s["title"] for s in reply["assistant_message"]["sources"]] == [
        "[시험] 포도 자료", "[시험] 초콜릿 자료",
    ]
    assert _count(db, Activity, member) == _count(db, HealthNote, member) == 0
    assert [event.event_type for event in _events(db, member)] == ["food_answer", "food_answer"]


@pytest.mark.parametrize(("text", "expected", "notes"), [
    ("마늘이랑 포도 먹여도 돼?", ["마늘", "포도"], 0),
    ("포도랑 초콜릿 먹어도 돼?", ["포도", "초콜릿"], 0),
    ("포도랑 초콜릿을 먹었어", ["포도", "초콜릿"], 2),
    ("초콜릿과 포도를 먹은 것 같아", ["초콜릿", "포도"], 0),
])
def test_each_builtin_food_reference_matches_its_card(
    member: Member, db: Session, text: str, expected: list[str], notes: int,
) -> None:
    from uuid import uuid4

    talk = member.talk()
    key = uuid4()
    reply = member.say(talk, text, key)
    assert member.say(talk, text, key) == reply
    message = reply["assistant_message"]
    items = [c for c in _cards(reply) if c["kind"] in ("warning", "answer")]
    assert len(items) == len(expected)
    for subject, item in zip(expected, items, strict=True):
        details = {entry["label"]: entry["value"] for entry in item["details"]}
        assert subject in item["title"] or details["먹은 것"] == subject
        assert details["출처 기관"] == "ASPCA"
        assert details["출처 주소"].startswith("https://www.aspca.org/")
        assert {
            "source_url": details["출처 주소"], "title": details["출처 제목"],
            "source_updated_on": details["자료 기준일"], "source_org": details["출처 기관"],
        } in message["sources"]
        if subject == "포도":
            assert "신장" in item["body"] and details["원문 날짜"] == "미표기"
        if subject == "초콜릿":
            assert "초콜릿" in item["body"]
            assert details["원문 날짜"] == details["자료 기준일"] == "2022-01-10"
    assert _count(db, HealthNote, member) == notes
    assert _count(db, Activity, member) == 0
    assert len(_events(db, member)) == len(expected)
    fetched = member.get(f"/conversations/{talk}/messages").json()["items"][0]
    assert fetched["cards"] == message["cards"] and fetched["sources"] == message["sources"]


def test_disease_explained_but_not_diagnosed(member: Member, db: Session) -> None:
    talk = member.talk()
    message = member.say(talk, "슬개골 탈구가 뭐야?")["assistant_message"]
    answer, = message["cards"]
    source, = message["sources"]
    details = {entry["label"]: entry["value"] for entry in answer["details"]}
    assert "무릎뼈" in answer["body"]
    assert source["source_org"] == details["출처 기관"] == "American College of Veterinary Surgeons"
    assert source["source_url"] == "https://www.acvs.org/small-animal/patellar-luxations/"
    assert details["원문 날짜"] == "미표기" and details["자료 기준일"] == "2026-12-28"
    advice = member.say(talk, "우리 개가 그 병이야?")["assistant_message"]
    assert not advice["sources"] and any("수의사" in card["title"] for card in advice["cards"])
    assert _count(db, Activity, member) == _count(db, HealthNote, member) == 0


def test_source_failure_keeps_warning_or_walk(
    member: Member, db: Session, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.knowledge import public_sources as public

    def broken(*args: object) -> None:
        raise ValueError("unavailable")

    monkeypatch.setattr(public, "lookup", broken)
    talk = member.talk()
    for text, expected in (("초코가 포도를 먹은 것 같아", "warning"), ("산책했어. 당뇨 증상은?", "notice")):
        message = member.say(talk, text)["assistant_message"]
        assert any(card["kind"] == expected for card in message["cards"])
        assert not message["sources"]
    assert _count(db, Activity, member) == 1 and _count(db, HealthNote, member) == 0


def test_medication_chat_replay_and_time_change(
    member: Member, db: Session,
) -> None:
    from datetime import time
    from uuid import uuid4

    from app.schedules.models import Schedule

    talk = member.talk()
    for text, expected in (
        ("초코가 약을 처방받았어", time(6)),
        ("초코 약 알림을 오후 7시 30분으로 바꿔줘", time(19, 30)),
        ("초코 약 알림을 13시 75분으로 바꿔줘", time(19, 30)),
    ):
        key = uuid4()
        reply = member.say(talk, text, key)
        assert member.say(talk, text, key) == reply
        assert [card["kind"] for card in _cards(reply)] == ["notice"]
        db.expire_all()
        row, = db.scalars(select(Schedule).where(Schedule.pet_id == member.pet_id))
        assert row.start_time == expected and row.rrule == "FREQ=DAILY"
        assert _count(db, HealthNote, member) == 0


@pytest.mark.parametrize(("text", "notice"), [
    ("우리 개가 슬개골 탈구야?", "수의사와 상담"),
    ("우리 강아지도 당뇨인가요?", "수의사와 상담"),
    ("강아지 아토피 증상은 뭐야?", "검토 자료"),
    ("고양이의 호흡기 질환을 알려줘", "검토 자료"),
])
def test_diagnosis_and_unknown_topic_do_not_create_records(
    member: Member, db: Session, text: str, notice: str,
) -> None:
    message = member.say(member.talk(), text)["assistant_message"]
    card, = message["cards"]
    assert card["kind"] == "notice" and notice in card["title"] and not message["sources"]
    assert _count(db, HealthNote, member) == _count(db, Activity, member) == 0


@pytest.mark.parametrize("text", [
    "초코 약 먹어야 하는 건가요",
    "우리 강아지 약 먹여야 하는 걸까",
    "초코에게 투약이 필요한지 궁금해",
    "초코 약 먹었는지 알고 싶어",
    "초코 복약 알림을 오후 7시로 설정하지 마",
    "초코 약 먹어야 하는지 궁금해. 기침했어.",
    "오늘 병원 다녀왔어. 초코 약 먹어야 하는 건가요",
])
def test_medication_questions_are_not_doses(
    member: Member, db: Session, text: str,
) -> None:
    from app.schedules.models import Schedule
    from uuid import uuid4

    talk, key = member.talk(), uuid4()
    first = member.say(talk, text, key)
    assert member.say(talk, text, key) == first
    db.expire_all()
    notes = db.scalars(select(HealthNote).where(HealthNote.pet_id == member.pet_id)).all()
    assert [row.note_type for row in notes] == (["symptom"] if "기침" in text else [])
    assert _count(db, Activity, member) == int("다녀왔어" in text)
    assert _count(db, Schedule, member) == 0
    if text == "초코 약 먹어야 하는 건가요":
        assert any("수의사" in c["title"] for c in _cards(first))


@pytest.mark.parametrize("text", [
    "초코 약 먹었어", "초코 약 먹였어", "초코 투약 완료",
    "초코 약 먹였고 몸무게는 4.2kg이야.",
])
def test_explicit_dose_remains_a_note(member: Member, db: Session, text: str) -> None:
    from app.schedules.models import Schedule

    member.say(member.talk(), text)
    db.expire_all()
    notes = db.scalars(select(HealthNote).where(HealthNote.pet_id == member.pet_id)).all()
    assert [row.note_type for row in notes] == ["medication"]
    assert _count(db, Schedule, member) == 0
    measurements = db.scalars(select(WeightMeasurement).where(WeightMeasurement.pet_id == member.pet_id))
    assert [str(row.weight_kg) for row in measurements] == (["4.20"] if "몸무게" in text else [])
