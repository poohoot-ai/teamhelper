"""FR-075. 검토한 질병 자료에서만 일반 정보를 찾는 읽기 전용 기능."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal
from unicodedata import normalize

from app.ai.errors import AiError
from app.ai.schemas import KnowledgeQuery, Species


@dataclass(frozen=True)
class Evidence:
    species: Literal["dog", "cat", "both"]
    subject: str
    purpose: str
    summary: str
    title: str
    source_org: str
    source_url: str
    as_of: date
    published: date | None = None
    reviewed: bool = False


@dataclass(frozen=True)
class Answer:
    status: Literal["found", "consult", "not_found", "error"]
    text: str
    evidence: Evidence | None = None


# ACVS 원문 Overview와 대조한 한국어 요약. 기준일과 원문 날짜를 구별한다.
_LIBRARY = (
    Evidence(
        species="dog", subject="슬개골탈구", purpose="정보",
        summary="개의 슬개골 탈구는 무릎뼈가 정상적으로 놓이는 허벅지뼈의 홈을 벗어난 상태예요.",
        title="Patellar Luxations", source_org="American College of Veterinary Surgeons",
        source_url="https://www.acvs.org/small-animal/patellar-luxations/",
        as_of=date(2026, 12, 28), reviewed=True,
    ),
)
Retrieve = Callable[[KnowledgeQuery], Sequence[Evidence]]
_TOPIC = re.compile(r"슬개골탈구|당뇨(?:병)?|관절염|만성신장질환")
_PERSONAL = re.compile(
    r"진단|처방|투약|먹여|용법|용량|약(?:을|은|이|줘|추천|몇|얼마)|치료|수술|"
    r"맞(?:아|나|지)|(?:이|그|저)병|일까|인가요|걸린|걸렸|의심|가능성|증상같|"
    r"(?:우리|저희|내|제)(?:집)?(?:개|견|강아지|반려|아이|고양이|냥이|애)"
)
_INFO = re.compile(r"뭐|무엇|뜻|어떤병|정의|설명|알려|정보|궁금|어떤질병")
_OTHER = re.compile(r"증상|예방|관리|원인|검사|징후|이유|왜|예후|비용|확률|[0-9]")


def _local(query: KnowledgeQuery) -> tuple[Evidence, ...]:
    return tuple(item for item in _LIBRARY if item.subject == query.subject)


def answer(text: str, species: Species, *, retrieve: Retrieve = _local) -> Answer:
    """원문은 로컬 의도 확인에만 쓴다. 검색 함수에 전달하는 값은 정해진 용어뿐이다."""
    value = re.sub(r"\s+", "", normalize("NFKC", text)).casefold()
    if _PERSONAL.search(value):
        return Answer("consult", "개별 진단이나 처방, 약의 양은 동물병원에서 수의사와 상담해 주세요.")
    missing = Answer("not_found", "질문에 맞는 검토 자료를 찾지 못했어요. 걱정되면 수의사와 상담해 주세요.")
    terms = set(_TOPIC.findall(value))
    conflict = r"고양이|반려묘|냥이" if species == "dog" else r"강아지|반려견|(?:^|우리)개(?:는|가|의|도|에서)"
    if (len(terms) != 1 or species not in ("dog", "cat") or re.search(conflict, value)
            or not _INFO.search(value) or _OTHER.search(value)):
        return missing
    query = KnowledgeQuery(category="disease", species=species, subject=terms.pop(), context="정보")
    try:
        # 검색 우선순위나 링크만 믿지 않는다. 출처와 문장의 승인 판본이 모두 같아야 한다.
        valid = {
            item for item in retrieve(query)
            if isinstance(item, Evidence) and item.reviewed and item in _LIBRARY
            and item.subject == query.subject and item.species in (species, "both")
            and item.purpose == query.context
        }
    except (AiError, OSError, ValueError, TypeError):
        return Answer("error", "지금은 질병 정보를 확인할 수 없어요. 잠시 뒤 다시 물어봐 주세요.")
    if len(valid) != 1:
        return missing
    source = valid.pop()
    return Answer("found", source.summary + " 일반적인 정보이며 개별 진단은 수의사와 상담해 주세요.", source)
