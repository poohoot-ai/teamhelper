"""가짜 AI가 인터페이스의 약속을 지키는지 확인한다."""

import uuid
from datetime import date

import pytest

from app.ai.fakes import FakePhotoReviewer, FakePrivacyChecker
from app.ai.provider import get_ai_services
from app.ai.schemas import KnowledgeQuery, PhotoInput, RawDocumentImage, RecordContext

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
    assert result.question is not None and result.question.subject == "포도"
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


def test_search_without_evidence_is_empty():
    query = KnowledgeQuery(category="disease", species="dog", subject="감기")
    assert ai.knowledge_searcher.search(query) == []


def test_number_without_unit_is_not_guessed():
    weight = ai.record_extractor.extract("초코 4.5", CONTEXT).weight
    assert weight is not None and weight.unit is None
    assert ai.record_extractor.extract("초코 30분 산책했어", CONTEXT).weight is None
