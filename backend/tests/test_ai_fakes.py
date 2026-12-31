"""가짜 AI가 인터페이스의 약속을 지키는지 확인한다."""

import uuid
from datetime import date

import pytest

from app.ai.fakes import FakePhotoReviewer, FakePrivacyChecker
from app.ai.interfaces import EMBEDDING_DIMENSIONS
from app.ai.provider import get_ai_services
from app.ai.schemas import PhotoInput, RawDocumentImage, RecordContext

ai = get_ai_services()
CONTEXT = RecordContext(today=date(2026, 12, 20), pet_name="초코", species="dog")


def _photos(count: int) -> list[PhotoInput]:
    return [
        PhotoInput(photo_id=uuid.uuid4(), image=b"image", mime_type="image/jpeg")
        for _ in range(count)
    ]


def test_records_are_split():
    result = ai.record_extractor.extract("병원 다녀왔고 기침했어. 5.2kg이야", CONTEXT)
    assert [activity.activity_type for activity in result.activities] == ["vet"]
    assert len(result.health_notes) == 1
    assert result.weight is not None and float(result.weight.value) == 5.2


def test_food_question_is_not_a_record():
    result = ai.record_extractor.extract("강아지가 포도 먹어도 돼?", CONTEXT)
    assert [(q.subject, q.ate) for q in result.questions] == [("포도", False)]
    assert not result.activities and not result.health_notes


def test_review_takes_two_photos_at_most():
    photos = _photos(2)
    summaries = ai.photo_reviewer.review(photos)
    assert [summary.photo_id for summary in summaries] == [photo.photo_id for photo in photos]
    with pytest.raises(ValueError):
        ai.photo_reviewer.review(_photos(3))


def test_mixed_photos_are_uncertain_groups():
    photos = _photos(4)
    reviewer = FakePhotoReviewer({photo.photo_id: "집" for photo in photos[2:]})
    summaries = [*reviewer.review(photos[:2]), *reviewer.review(photos[2:])]
    groups = ai.photo_grouper.group(summaries, "공원에서 산책했어").groups
    assert [len(group.photo_ids) for group in groups] == [2, 2]
    assert all(group.uncertain for group in groups)


def test_document_is_masked_checked_then_extracted():
    result = ai.document_masker.mask(RawDocumentImage(image=b"image", mime_type="image/png"))
    assert ai.privacy_checker.check(result.masked).is_safe
    assert ai.medical_extractor.extract(result.masked).hospital_name is None
    assert not FakePrivacyChecker(["주소로 보이는 글자"]).check(result.masked).is_safe


def test_embeddings_have_the_db_size_and_similar_words_are_close():
    grape, raisin, walk = ai.embedder.embed(["청포도", "포도", "산책"])
    assert len(grape) == EMBEDDING_DIMENSIONS
    near = sum(a * b for a, b in zip(grape, raisin, strict=True))
    far = sum(a * b for a, b in zip(grape, walk, strict=True))
    assert near > far


def test_pet_name_is_not_a_food():
    context = CONTEXT.model_copy(update={"pet_name": "포도"})
    assert ai.record_extractor.extract("포도랑 산책했어", context).questions == []
    assert [q.subject for q in ai.record_extractor.extract("포도가 초콜릿 먹었어", context).questions] == ["초콜릿"]


def test_number_without_unit_is_not_guessed():
    weight = ai.record_extractor.extract("초코 4.5", CONTEXT).weight
    assert weight is not None and weight.unit is None
    assert ai.record_extractor.extract("초코 30분 산책했어", CONTEXT).weight is None


@pytest.mark.parametrize("text,route", [
    ("부탁할게", "clarify"),
    ("앨범 만들어줘", "unsupported"),
    ("사진을 찾아줘", "unsupported"),
    ("진단해 줘", "out_of_scope"),
    ("약 처방해 줘", "out_of_scope"),
    ("안녕", "out_of_scope"),
    ("내일 병원 예약", "unsupported"),
])
def test_development_routes_do_not_produce_a_record(text: str, route: str) -> None:
    from app.ai.fakes import FakeRecordExtractor

    outcome = FakeRecordExtractor().analyze(text, CONTEXT)
    assert not outcome.record.model_dump(exclude_defaults=True)
    if route == "unsupported":
        assert any("아직" in line for line in outcome.questions)
    elif route == "out_of_scope":
        assert any("일반 정보" in line for line in outcome.questions)
    else:
        assert any("알려" in line for line in outcome.questions)


@pytest.mark.parametrize("text", [
    "옆집 강아지가 병원에 갔어",
    "산책했어. 아니, 산책을 안 했어",
    "사료 30g 먹였어",
    "기침을 안 했어",
    "병원에 가야 하는데",
    "미용했으면 좋겠어",
])
def test_nonfacts_do_not_become_records_in_mock_mode(text: str) -> None:
    result = ai.record_extractor.extract(text, CONTEXT)
    assert not result.activities and not result.health_notes and not result.weight


@pytest.mark.parametrize(("text", "routes", "subject"), [
    ("당뇨 약 처방해줘", ["out_of_scope"], None),
    ("당뇨 약 처방해줘. 일반적인 강아지 당뇨 증상은?", ["out_of_scope", "disease"], "당뇨"),
    ("모레 미용 예약해 줘", ["schedule"], None),
    ("오늘 산책했어. 내일 병원 예약해 줘", ["schedule", "activity"], None),
])
def test_dev_clarification_and_route_separation(
    text: str, routes: list[str], subject: str | None
) -> None:
    from app.ai.fakes import FakeRecordExtractor

    outcome = FakeRecordExtractor().analyze(text, CONTEXT)
    assert outcome.intents == routes
    assert (outcome.record.questions[0].subject if outcome.record.questions else None) == subject
