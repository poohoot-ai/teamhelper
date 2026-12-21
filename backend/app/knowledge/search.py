"""검수한 지식 자료 찾기 (DB 설계서 RAG 규칙, NFR-021).

검수(reviewed)된 자료 중 같은 분류, 같은 종(또는 both)만 찾는다.
대상 이름이나 다른 이름이 질문과 같으면 먼저 쓰고, 아니면 벡터 거리가 가까운 것만 쓴다.
"""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.ai.interfaces import Embedder
from app.ai.schemas import KnowledgeHit, KnowledgeQuery
from app.knowledge.models import KnowledgeChunk, KnowledgeDocument

_CANDIDATES = 20


def search(
    session: Session,
    embedder: Embedder,
    query: KnowledgeQuery,
    *,
    max_distance: float,
    limit: int = 3,
) -> list[KnowledgeHit]:
    """근거가 없으면 빈 목록을 준다. 임베딩이 실패하면 AiError를 그대로 낸다."""
    text = f"{query.subject} {query.context}" if query.context else query.subject
    vector = embedder.embed([text])[0]
    named = or_(
        KnowledgeDocument.subject == query.subject,
        KnowledgeDocument.aliases.contains([query.subject]),
    )
    distance = KnowledgeChunk.embedding.cosine_distance(vector).label("distance")
    rows = session.execute(
        select(KnowledgeDocument, KnowledgeChunk.content, distance, named.label("named"))
        .join(KnowledgeChunk, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .where(
            KnowledgeDocument.review_status == "reviewed",
            KnowledgeDocument.category == query.category,
            KnowledgeDocument.species.in_([query.species, "both"]),
        )
        .order_by(named.desc(), distance)
        .limit(_CANDIDATES)
    ).all()

    hits: list[KnowledgeHit] = []
    seen = set()
    for document, content, gap, is_named in rows:
        if document.id in seen or (not is_named and gap > max_distance):
            continue
        seen.add(document.id)
        hits.append(
            KnowledgeHit(
                document_id=document.id,
                title=document.title,
                content=content,
                source_org=document.source_org,
                source_url=document.source_url,
                source_updated_on=document.source_updated_on,
                score=max(0.0, 1.0 - gap),
            )
        )
        if len(hits) == limit:
            break
    return hits
