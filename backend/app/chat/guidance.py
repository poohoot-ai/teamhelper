"""음식·질병 질문 답변과 섭취 경고 (API-025 처리 규칙, FR-073~075, NFR-021, NFR-024).

- 검수한 자료로만 답하고 출처를 함께 준다. 질문과 답변은 건강 기록으로 저장하지 않는다.
- 먹었거나 먹은 것으로 의심되면 검색이 실패해도 동물병원 연락을 권한다. 같은 날 같은 음식은 한 번만.
- 진단·처방·용량은 말하지 않는다. 검색이 실패해도 다른 기록 저장은 막지 않는다.
"""

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.ai.errors import AiError
from app.ai.interfaces import Embedder
from app.ai.schemas import KnowledgeHit, KnowledgeQuery, KnowledgeQuestion
from app.chat import cards
from app.chat.models import GuidanceEvent, Message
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
    message: Message,
    question: KnowledgeQuestion,
    today: date,
) -> Guidance:
    hits, status = _search(session, embedder, pet, question)
    sources = [_source(hit) for hit in hits]
    top = hits[0] if hits else None
    if question.ate:
        event = "food_warning"
        dedupe_key = f"{question.category}:{question.subject}:{today.isoformat()}"
    else:
        event = f"{question.category}_answer"
        dedupe_key = None

    if not _record(session, pet, message, event, status, top, dedupe_key):
        return Guidance([cards.already_warned(question.subject)])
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


def _record(
    session: Session,
    pet: Pet,
    message: Message,
    event: str,
    status: str,
    top: KnowledgeHit | None,
    dedupe_key: str | None,
) -> bool:
    """안내 이력을 남긴다. 같은 섭취 사건의 경고가 이미 있으면 False."""
    inserted = session.execute(
        insert(GuidanceEvent)
        .values(
            user_id=pet.user_id,
            pet_id=pet.id,
            event_type=event,
            evidence_status=status,
            message_id=message.id,
            knowledge_document_id=top.document_id if top else None,
            dedupe_key=dedupe_key,
        )
        .on_conflict_do_nothing(constraint="uq_guidance_events_dedupe")
        .returning(GuidanceEvent.id)
    ).first()
    return inserted is not None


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
