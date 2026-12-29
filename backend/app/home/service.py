"""홈 요약. 여러 도메인의 최근 기록과 다가오는 일정을 모은다 (FR-017)."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.activities import records
from app.core.clock import today_kst
from app.core.schemas import CursorQuery, DateRangeQuery
from app.feed import posts
from app.health import visits
from app.health.models import HealthNote
from app.health.schemas import HealthNote as HealthNoteView
from app.home import schemas
from app.pets.models import Pet
from app.schedules.models import Schedule, ScheduleOccurrence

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
        upcoming_occurrences=_upcoming(session, pet),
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


def _upcoming(session: Session, pet: Pet) -> list[schemas.Occurrence]:
    """오늘 이후의 예정 회차를 날짜순으로 준다. 같은 날은 시각이 없는 일정이 먼저 온다."""
    rows = session.execute(
        select(ScheduleOccurrence, Schedule)
        .join(Schedule, Schedule.id == ScheduleOccurrence.schedule_id)
        .where(
            Schedule.pet_id == pet.id,
            ScheduleOccurrence.status == "planned",
            ScheduleOccurrence.occurs_on >= today_kst(),
        )
        .order_by(
            ScheduleOccurrence.occurs_on,
            ScheduleOccurrence.start_time.asc().nulls_first(),
            ScheduleOccurrence.id,
        )
        .limit(_OCCURRENCES)
    )
    return [
        schemas.Occurrence(
            id=row.id,
            schedule_id=schedule.id,
            title=row.title_override or schedule.title,
            schedule_type=schedule.schedule_type,
            occurs_on=row.occurs_on,
            start_time=row.start_time,
            is_recurring=schedule.rrule is not None,
            recurrence_text=None,  # 반복 규칙 문구는 일정 API(#77)에서 만든다.
            status=row.status,
            activity=None,  # 예정 회차에는 연결된 활동이 없다.
            remind_at=row.remind_at,
        )
        for row, schedule in rows
    ]
