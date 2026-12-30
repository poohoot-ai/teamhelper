"""음식·질병 질문 답변과 섭취 경고 (API-025 처리 규칙, FR-073~075, NFR-021, NFR-024).

- 검수한 자료로만 답하고 출처를 함께 준다. 질문과 답변은 건강 기록으로 저장하지 않는다.
- 먹었거나 먹은 것으로 의심되면 검색이 실패해도 동물병원 연락을 권한다. 같은 날 같은 음식은 한 번만.
- 진단·처방·용량은 말하지 않는다. 검색이 실패해도 다른 기록 저장은 막지 않는다.
"""

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.ai import disease_info
from app.ai.errors import AiError
from app.ai.intent import knowledge_span
from app.ai.interfaces import Embedder
from app.ai.schemas import KnowledgeHit, KnowledgeQuery, KnowledgeQuestion
from app.chat import cards
from app.chat.models import GuidanceEvent, Message
from app.chat.schemas import Card, CardDetail, Source
from app.core.config import get_settings
from app.knowledge import public_sources as public
from app.knowledge import search
from app.knowledge.models import KnowledgeDocument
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
    event = "food_warning" if question.ate else f"{question.category}_answer"
    name = question.subject
    key = f"{question.category}:{name}:{today.isoformat()}" if question.ate else None
    inquiry = knowledge_span(message.content) if not question.ate else None

    # 개별 진단이나 약 용량 등 판단을 요청한 문장으로 지식 검색을 하지 않는다.
    if not question.ate and not inquiry:
        return Guidance([cards.notice("개별 진단이나 처방은 수의사와 상담해 주세요.")])

    try:
        # 읽기 오류가 같은 메시지의 산책이나 몸무게까지 롤백하지 않게 한다.
        with session.begin_nested():
            hits, answer = _evidence(session, embedder, pet, question, inquiry)
        status = "found" if hits or answer else "not_found"
    except (AiError, OSError, SQLAlchemyError, ValueError):
        hits, answer, status = [], None, "error"

    top = hits[0] if hits else None
    if not _record(session, pet, message, event, status, top, key):
        return Guidance([cards.already_warned(name)])

    sources = [_source(hit) for hit in hits]
    published = None
    if answer:
        text, source, published = answer
        sources = [source]
    elif top:
        text = _excerpt(top.content)

    if question.ate:
        card = cards.food_warning(name, top)
        if answer:
            card.body = f"{card.body}\n{text}"
    elif status == "error":
        return Guidance([cards.notice("지금은 정보를 찾을 수 없어요. 잠시 뒤 다시 물어봐 주세요.")])
    elif top:
        card = cards.answer(name, text, top)
    elif answer:
        card = Card(
            kind="answer", title=f"{name} 관련 자료를 찾았어요", body=text,
            details=[], actions=[], target=None, target_deleted=False, photo_upload_id=None, post_ids=[],
        )
    else:
        return Guidance([cards.no_evidence(name)])

    if sources:
        card.details.extend(source_details(sources[0], published))
    return Guidance([card], sources)


def _evidence(
    session: Session, embedder: Embedder, pet: Pet, question: KnowledgeQuestion, inquiry: str | None,
) -> tuple[list[KnowledgeHit], tuple[str, Source, date | None] | None]:
    name, category = question.subject, question.category
    if category == "disease" and name == "슬개골탈구":
        response = disease_info.answer(inquiry or "", pet.species)
        if response.status == "error":
            raise ValueError("reference_unavailable")
        if ref := response.evidence:
            source = Source(
                title=ref.title, source_org=ref.source_org,
                source_url=ref.source_url, source_updated_on=ref.as_of,
            )
            return [], (response.text, source, ref.published)
        return [], None

    # 검색 범위는 정규화한 주제·종·분류다. 사용자 문장, 식별자, 진료 내용은 보내지 않는다.
    query = KnowledgeQuery(category=category, species=pet.species, subject=name)
    hits = search.search(
        session, embedder, query, max_distance=get_settings().knowledge_max_distance
    )
    # 유사도만 높은 다른 주제를 다중 경고의 근거로 넣지 않는다.
    named = set(session.scalars(select(KnowledgeDocument.id).where(
        KnowledgeDocument.category == category,
        (KnowledgeDocument.subject == name) | KnowledgeDocument.aliases.contains([name]),
    )))
    relevant = [hit for hit in hits if hit.document_id in named or name in hit.content]
    if relevant or named:
        # 미검수나 종 불일치로 제외한 문서를 정적 자료로 우회하지 않는다.
        return relevant, None

    topic = "포도" if name == "청포도" else name
    facet = "위험" if question.ate else public.purpose(inquiry or "", pet.species, topic, category)
    if facet and (passage := public.lookup(pet.species, topic, category, facet)):
        source, published = public_reference(passage)
        return [], (passage.evidence, source, published)
    return [], None


def source_details(source: Source, published: date | None) -> list[CardDetail]:
    """링크를 해당 카드에 한정한다. 원문의 날짜와 검토 자료 기준일은 다를 수 있다."""
    return [CardDetail(label=label, value=value, badge=None) for label, value in (
        ("출처 기관", source.source_org),
        ("자료 기준일", source.source_updated_on.isoformat()),
        ("출처 제목", source.title),
        ("출처 주소", source.source_url),
        ("원문 날짜", published.isoformat() if published else "미표기"),
    )]


def public_reference(item: public.Passage) -> tuple[Source, date | None]:
    page = item.page
    published = date.fromisoformat(page.published) if page.published else None
    return Source(
        title=page.title, source_org=page.org, source_url=page.url,
        source_updated_on=published or date.fromisoformat(public.CHECKED),
    ), published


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
