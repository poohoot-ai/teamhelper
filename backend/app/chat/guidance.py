"""음식·질병 질문 답변과 섭취 경고 (API-025 처리 규칙, FR-073~075, NFR-021, NFR-024).

- 검수한 자료로만 답하고 출처를 함께 준다. 질문과 답변은 건강 기록으로 저장하지 않는다.
- 먹었거나 먹은 것으로 의심되면 검색이 실패해도 동물병원 연락을 권한다. 말할 때마다 전체 경고를 준다.
- 진단·처방·용량은 말하지 않는다. 검색이 실패해도 다른 기록 저장은 막지 않는다.
"""

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.ai.errors import AiError
from app.ai.interfaces import Embedder
from app.ai.schemas import KnowledgeHit, KnowledgeQuery, KnowledgeQuestion
from app.chat import cards
from app.chat.schemas import Card, Source
from app.core.config import get_settings
from app.knowledge import search
from app.pets.models import Pet

_EXCERPT = 300


@dataclass
class Guidance:
    cards: list[Card] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)


def guide(
    session: Session,
    embedder: Embedder,
    *,
    pet: Pet,
    question: KnowledgeQuestion,
) -> Guidance:
    hits, status = _search(session, embedder, pet, question)
    sources = [_source(hit) for hit in hits]
    top = hits[0] if hits else None
    if question.ate:
        return Guidance([cards.food_warning(question.subject, top)], sources)
    if status == "error":
        return Guidance([cards.notice("지금은 정보를 찾을 수 없어요. 잠시 뒤 다시 물어봐 주세요.")])
    if top is None:
        return Guidance([cards.no_evidence(question.subject)])
    return Guidance([cards.answer(question.subject, _excerpt(top.content), top)], sources)


def _search(
    session: Session, embedder: Embedder, pet: Pet, question: KnowledgeQuestion
) -> tuple[list[KnowledgeHit], str]:
    query = KnowledgeQuery(
        category=question.category, species=pet.species, subject=question.subject
    )
    try:
        hits = search.search(
            session, embedder, query, max_distance=get_settings().knowledge_max_distance
        )
    except AiError:
        return [], "error"
    return hits, "found" if hits else "not_found"


def _source(hit: KnowledgeHit) -> Source:
    return Source(
        title=hit.title,
        source_org=hit.source_org,
        source_url=hit.source_url,
        source_updated_on=hit.source_updated_on,
    )


def _excerpt(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= _EXCERPT else text[: _EXCERPT - 1] + "…"
