"""#115. 일반 질병 질문은 읽기 전용이며 출처와 목적이 확인된 경우에만 설명한다."""

from dataclasses import replace
from datetime import date

import pytest

from app.ai.disease_info import Answer, Evidence, answer
from app.ai.errors import AiUnavailableError
from app.ai.schemas import KnowledgeQuery


def _reject(query: KnowledgeQuery) -> tuple[Evidence, ...]:
    pytest.fail("검색하면 안 되는 질문")


def _verified() -> Evidence:
    source = answer("슬개골 탈구가 뭐야?", "dog").evidence
    assert source is not None
    return source


def test_definition_and_traceable_reference() -> None:
    response = answer("슬개골 탈구가 뭐야?", "dog")
    assert response.status == "found"
    source = _verified()
    assert source.summary in response.text and "무릎뼈" in response.text
    assert source.title == "Patellar Luxations"
    assert source.source_org == "American College of Veterinary Surgeons"
    assert source.source_url == "https://www.acvs.org/small-animal/patellar-luxations/"
    assert source.as_of == date(2026, 12, 28) and source.published is None
    assert source.species == "dog" and source.reviewed


@pytest.mark.parametrize("text", [
    "우리 개가 그 병이야?", "우리 강아지는 슬개골 탈구가 맞아?",
    "슬개골 탈구 약 처방해 줘", "강아지 슬개골 탈구 약 얼마나 먹여?",
    "슬개골 탈구 알려줘. 내 고양이 약 용량도 알려줘", "노령견 관절염 진단해줘",
])
def test_individual_advice_never_retrieves(text: str) -> None:
    result = answer(text, "dog", retrieve=_reject)
    assert result.status == "consult" and "수의사" in result.text and result.evidence is None


@pytest.mark.parametrize("text", [
    "슬개골 탈구 예방 방법이 뭐야?", "슬개골 탈구랑 당뇨는 뭐야?",
    "슬개골 탈구 증상 알려줘", "고양이 슬개골 탈구가 뭐야?", "알 수 없는 병이에요.",
])
def test_wrong_context(text: str) -> None:
    assert answer(text, "dog", retrieve=_reject).status == "not_found"


def test_checked_subject_and_species_only() -> None:
    source = _verified()
    assert answer("슬개골 탈구 뜻이 뭐야?", "cat").status == "not_found"
    for change in (
        {"reviewed": False}, {"species": "cat"}, {"subject": "관절염"}, {"purpose": "예방"},
        {"summary": "별개 근거"}, {"source_url": "https://www.acvs.org.invalid/path"},
        {"source_org": "다른 기관"}, {"title": "다른 자료"}, {"as_of": date(2000, 1, 1)},
    ):
        wrong = replace(source, **change)
        result = answer("슬개골탈구 뜻을 알려 줘", "dog", retrieve=lambda _: [wrong])
        assert result.status == "not_found" and result.evidence is None


def test_retrieval_receives_no_identifiers_or_health_details() -> None:
    seen = []

    def retrieve(query: KnowledgeQuery) -> list[Evidence]:
        seen.append(query.model_dump())
        return [_verified()]

    result = answer("sample@example.org 원문 비공개. 슬개골 탈구가 뭐야?", "dog", retrieve=retrieve)
    assert seen == [dict(category="disease", species="dog", subject="슬개골탈구", context="정보")]
    assert result.status == "found" and "비공개" not in result.text


def test_retrieval_error_does_not_expose_input_or_details() -> None:
    def broken(query: KnowledgeQuery) -> list[Evidence]:
        raise AiUnavailableError("fixture-error")

    result = answer("슬개골 탈구가 뭐야?", "dog", retrieve=broken)
    assert result.status == "error" and "확인할 수 없" in result.text
    assert "fixture-error" not in result.text and result.evidence is None
    assert set(Answer.__annotations__) == {"status", "text", "evidence"}
