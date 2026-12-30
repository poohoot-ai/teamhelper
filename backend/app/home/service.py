"""홈 요약. 여러 도메인의 최근 기록과 다가오는 일정을 모은다 (FR-017)."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.activities import records
from app.core.schemas import CursorQuery, DateRangeQuery
from app.feed import posts
from app.health import visits
from app.health.models import HealthNote
from app.health.schemas import HealthNote as HealthNoteView
from app.home import schemas
from app.pets.models import Pet
from app.schedules import service as schedules

# 화면설계서 SCR-02의 개수
_POSTS = 4
_ACTIVITIES = 4
_VISITS = 2
_OCCURRENCES = 3


def read_home(session: Session, pet: Pet) -> schemas.Home:
    any_day = DateRangeQuery(date_from=None, date_to=None)
    return schemas.Home(
        recent_posts=posts.list_feed(session, pet, any_day, _first(_POSTS)).items,
        recent_activities=records.list_activities(session, pet, any_day, _first(_ACTIVITIES)).items,
        recent_health_notes=_latest_notes(session, pet),
        recent_medical_visits=visits.list_visits(session, pet, _first(_VISITS)).items,
        upcoming_occurrences=schedules.upcoming(session, pet, _OCCURRENCES),
    )


def _first(limit: int) -> CursorQuery:
    return CursorQuery(limit=limit, cursor=None)


def _latest_notes(session: Session, pet: Pet) -> list[HealthNoteView]:
    """증상·투약·기타의 가장 최근 메모를 1건씩 준다. 증상이 많아도 지난 투약이 밀려나지 않는다."""
    rows = session.scalars(
        select(HealthNote)
        .ext(distinct_on(HealthNote.note_type))
        .where(HealthNote.pet_id == pet.id)
        .order_by(HealthNote.note_type, HealthNote.noted_on.desc(), HealthNote.id.desc())
    )
    newest_first = sorted(rows, key=lambda row: (row.noted_on, row.id), reverse=True)
    return [HealthNoteView.model_validate(row, from_attributes=True) for row in newest_first]
