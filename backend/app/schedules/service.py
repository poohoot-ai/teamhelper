"""일정과 회차의 저장·조회·수정·삭제 (API-070~074, 089).

반복 일정은 회차를 400일 앞까지 만들어 둔다. generated_until은 만들어 둔 마지막 날짜이고
extend_recurring이 늘려 간다. 일정을 완료해도 활동은 만들지 않는다(FR-067).
"""

import calendar
import uuid
from collections.abc import Iterable, Sequence
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import delete, func, select, tuple_
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.activities.records import activity_views
from app.core.clock import KST, today_kst
from app.core.errors import ApiError, ErrorDetail
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import CursorQuery, Page, Ref
from app.pets.models import Pet
from app.schedules import schemas
from app.schedules.models import Schedule, ScheduleOccurrence
from app.schedules.recurrence import dates_between, describe, first_date, format_rule, parse_rule

REMIND_TIME = time(6)
# 회차를 얼마나 앞까지 만들어 둘지.
_GENERATE_AHEAD = timedelta(days=400)
_NEVER = date.max


def remind_at_for(schedule_type: str, occurs_on: date, now: datetime) -> datetime | None:
    """당일 오전 6시(한국 시각). 산책이거나 이미 지났으면 알리지 않는다."""
    if schedule_type == "walk":
        return None
    remind_at = datetime.combine(occurs_on, REMIND_TIME, KST)
    return remind_at if remind_at > now else None


# --- 회차 만들기 ---


def _last_date(schedule: Schedule, today: date) -> date:
    limit = max(today, schedule.starts_on) + _GENERATE_AHEAD
    return min(limit, schedule.ends_on) if schedule.ends_on else limit


def _generate(session: Session, schedule: Schedule, first: date, now: datetime) -> None:
    """first부터 회차를 만든다. 이미 있는 원래 날짜는 다시 만들지 않는다."""
    rule = parse_rule(schedule.rrule) if schedule.rrule else None
    last = _last_date(schedule, now.astimezone(KST).date()) if rule else schedule.starts_on
    existing = set(
        session.scalars(
            select(ScheduleOccurrence.original_date).where(
                ScheduleOccurrence.schedule_id == schedule.id
            )
        )
    )
    session.add_all(
        ScheduleOccurrence(
            schedule_id=schedule.id,
            original_date=day,
            occurs_on=day,
            start_time=schedule.start_time,
            remind_at=remind_at_for(schedule.schedule_type, day, now),
        )
        for day in dates_between(schedule.starts_on, rule, first, last)
        if day not in existing
    )
    schedule.generated_until = max(last, schedule.starts_on)
    session.flush()


def create_schedule(
    session: Session,
    pet: Pet,
    *,
    created_by: uuid.UUID,
    title: str,
    schedule_type: str,
    starts_on: date,
    start_time: time | None,
    rrule: str | None,
    ends_on: date | None,
    source_message_id: uuid.UUID | None,
    now: datetime,
) -> Schedule:
    """챗봇이 부른다. commit하지 않는다."""
    if rrule:
        rrule = format_rule(parse_rule(rrule))
        # "매주 화요일"을 수요일에 말하면 첫 회차인 다음 화요일이 시작일이다.
        starts_on = first_date(starts_on, parse_rule(rrule))
    schedule = Schedule(
        user_id=pet.user_id,
        pet_id=pet.id,
        created_by=created_by,
        title=title,
        schedule_type=schedule_type,
        starts_on=starts_on,
        start_time=start_time,
        rrule=rrule,
        ends_on=ends_on,
        generated_until=starts_on,
        source_message_id=source_message_id,
    )
    session.add(schedule)
    session.flush()
    _generate(session, schedule, starts_on, now)
    return schedule


def extend_recurring(session: Session, now: datetime) -> None:
    """하루에 한 번 부르면 된다. 반복 일정의 회차를 앞으로 더 만든다. commit하지 않는다."""
    today = now.astimezone(KST).date()
    schedules = session.scalars(
        select(Schedule)
        .where(
            Schedule.rrule.is_not(None),
            Schedule.generated_until < today + _GENERATE_AHEAD - timedelta(days=30),
            Schedule.generated_until < func.coalesce(Schedule.ends_on, _NEVER),
        )
        .with_for_update(skip_locked=True)
    ).all()
    for schedule in schedules:
        _generate(session, schedule, schedule.generated_until + timedelta(days=1), now)


def first_reminder(session: Session, schedule: Schedule) -> datetime | None:
    return session.scalar(
        select(func.min(ScheduleOccurrence.remind_at)).where(
            ScheduleOccurrence.schedule_id == schedule.id
        )
    )


# --- 조회 ---


def recurrence_text(schedule: Schedule) -> str | None:
    return describe(parse_rule(schedule.rrule), schedule.starts_on) if schedule.rrule else None


def occurrence_views(
    session: Session, rows: Iterable[tuple[ScheduleOccurrence, Schedule]]
) -> list[schemas.Occurrence]:
    pairs = list(rows)
    linked = [row.activity_id for row, _ in pairs if row.activity_id]
    activities = {
        found.id: Ref(type="activity", id=found.id, date=found.occurred_on)
        for found in session.execute(
            select(Activity.id, Activity.occurred_on).where(Activity.id.in_(linked))
        )
    }
    return [
        schemas.Occurrence(
            id=row.id,
            schedule_id=schedule.id,
            title=row.title_override or schedule.title,
            schedule_type=schedule.schedule_type,
            occurs_on=row.occurs_on,
            start_time=row.start_time,
            is_recurring=schedule.rrule is not None,
            recurrence_text=recurrence_text(schedule),
            status=row.status,
            activity=activities.get(row.activity_id) if row.activity_id else None,
            remind_at=row.remind_at,
        )
        for row, schedule in pairs
    ]


def _occurrences(pet: Pet):
    return (
        select(ScheduleOccurrence, Schedule)
        .join(Schedule, Schedule.id == ScheduleOccurrence.schedule_id)
        .where(Schedule.pet_id == pet.id)
    )


_BY_TIME = (
    ScheduleOccurrence.occurs_on,
    ScheduleOccurrence.start_time.asc().nulls_first(),
    ScheduleOccurrence.id,
)


def upcoming(session: Session, pet: Pet, limit: int) -> list[schemas.Occurrence]:
    """오늘 이후의 예정 회차를 날짜순으로 준다."""
    rows = session.execute(
        _occurrences(pet)
        .where(ScheduleOccurrence.status == "planned", ScheduleOccurrence.occurs_on >= today_kst())
        .order_by(*_BY_TIME)
        .limit(limit)
    ).all()
    return occurrence_views(session, [(row, schedule) for row, schedule in rows])


def read_calendar(session: Session, pet: Pet, month: str) -> schemas.Calendar:
    year, number = (int(part) for part in month.split("-"))
    first = date(year, number, 1)
    last = date(year, number, calendar.monthrange(year, number)[1])
    activities = session.scalars(
        select(Activity)
        .where(Activity.pet_id == pet.id, Activity.occurred_on.between(first, last))
        .order_by(Activity.occurred_on, Activity.id)
    ).all()
    rows = session.execute(
        _occurrences(pet)
        .where(ScheduleOccurrence.occurs_on.between(first, last))
        .order_by(*_BY_TIME)
    ).all()
    days: dict[date, schemas.CalendarDay] = {}

    def day_of(day: date) -> schemas.CalendarDay:
        return days.setdefault(day, schemas.CalendarDay(date=day, activities=[], occurrences=[]))

    for activity in activity_views(session, activities):
        day_of(activity.occurred_on).activities.append(activity)
    for occurrence in occurrence_views(session, [(row, schedule) for row, schedule in rows]):
        day_of(occurrence.occurs_on).occurrences.append(occurrence)
    return schemas.Calendar(month=month, days=[days[day] for day in sorted(days)])


def _schedule_view(schedule: Schedule, next_occurs_on: date | None) -> schemas.Schedule:
    return schemas.Schedule(
        id=schedule.id,
        title=schedule.title,
        schedule_type=schedule.schedule_type,
        starts_on=schedule.starts_on,
        start_time=schedule.start_time,
        rrule=schedule.rrule,
        ends_on=schedule.ends_on,
        recurrence_text=recurrence_text(schedule),
        next_occurs_on=next_occurs_on,
    )


def _next_date():
    """다음 예정 날짜. 끝난 일정은 가장 먼 날짜로 두어 뒤에 놓는다."""
    return func.coalesce(
        select(func.min(ScheduleOccurrence.occurs_on))
        .where(
            ScheduleOccurrence.schedule_id == Schedule.id,
            ScheduleOccurrence.status == "planned",
            ScheduleOccurrence.occurs_on >= today_kst(),
        )
        .correlate(Schedule)
        .scalar_subquery(),
        _NEVER,
    )


def list_schedules(
    session: Session, pet: Pet, kind: str | None, page: CursorQuery
) -> Page[schemas.Schedule]:
    next_date = _next_date()
    query = select(Schedule, next_date).where(Schedule.pet_id == pet.id)
    if kind:
        recurring = Schedule.rrule.is_not(None)
        query = query.where(recurring if kind == "recurring" else ~recurring)
    if page.cursor:
        position = decode_cursor(page.cursor, date.fromisoformat)
        query = query.where(tuple_(next_date, Schedule.id) > position)
    rows = session.execute(query.order_by(next_date, Schedule.id).limit(page.limit + 1)).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    items = [_schedule_view(row, None if day == _NEVER else day) for row, day in shown]
    return Page[schemas.Schedule](
        items=items,
        next_cursor=encode_cursor(shown[-1][1].isoformat(), shown[-1][0].id) if has_more else None,
    )


# --- 회차 하나 ---


def _owned_occurrence(
    session: Session, pet: Pet, occurrence_id: uuid.UUID
) -> tuple[ScheduleOccurrence, Schedule]:
    found = session.execute(
        _occurrences(pet).where(ScheduleOccurrence.id == occurrence_id).with_for_update()
    ).first()
    if found is None:
        raise ApiError("not_found")
    return found[0], found[1]


def update_occurrence(
    session: Session, pet: Pet, occurrence_id: uuid.UUID, body: schemas.OccurrenceUpdate
) -> schemas.Occurrence:
    row, schedule = _owned_occurrence(session, pet, occurrence_id)
    sent = body.model_fields_set
    now = datetime.now(UTC)

    status = body.status or row.status
    if body.activity_id:
        if status != "done":
            raise ApiError("invalid_status")
        owner = session.scalar(select(Activity.pet_id).where(Activity.id == body.activity_id))
        if owner != pet.id:
            raise ApiError("not_found")
    if "activity_id" in sent:
        row.activity_id = body.activity_id
    if status != "done":  # 예정이나 건너뜀으로 되돌리면 연결도 푼다.
        row.activity_id = None
    row.status = status
    is_single = schedule.rrule is None  # 한 번뿐인 일정은 회차를 고치면 일정도 함께 바뀐다.
    if body.title:
        if is_single:
            schedule.title = body.title
        row.title_override = body.title if body.title != schedule.title else None
    if "start_time" in sent:
        row.start_time = body.start_time
        if is_single:
            schedule.start_time = body.start_time
    if body.occurs_on and body.occurs_on != row.occurs_on:
        row.occurs_on = body.occurs_on
        row.remind_at = remind_at_for(schedule.schedule_type, body.occurs_on, now)
        if is_single:
            schedule.starts_on = row.original_date = schedule.generated_until = body.occurs_on
    session.commit()
    return occurrence_views(session, [(row, schedule)])[0]


def delete_occurrence(session: Session, pet: Pet, occurrence_id: uuid.UUID) -> None:
    """반복하지 않는 일정이면 일정 자체를 지운다."""
    row, schedule = _owned_occurrence(session, pet, occurrence_id)
    session.delete(row if schedule.rrule else schedule)
    session.commit()


# --- 일정 전체 ---


def _owned_schedule(session: Session, pet: Pet, schedule_id: uuid.UUID) -> Schedule:
    schedule = session.scalar(
        select(Schedule)
        .where(Schedule.id == schedule_id, Schedule.pet_id == pet.id)
        .with_for_update()
    )
    if schedule is None:
        raise ApiError("not_found")
    return schedule


def update_schedule(
    session: Session, pet: Pet, schedule_id: uuid.UUID, body: schemas.ScheduleUpdate
) -> schemas.Schedule:
    schedule = _owned_schedule(session, pet, schedule_id)
    sent, now, today = body.model_fields_set, datetime.now(UTC), today_kst()
    apply_from = body.apply_from or today

    new_rule = body.rrule if "rrule" in sent else schedule.rrule
    new_end = body.ends_on if "ends_on" in sent else schedule.ends_on
    if new_end and (new_rule is None or new_end < schedule.starts_on):
        reason = (
            "반복 일정에만 종료일을 넣을 수 있어요."
            if new_rule is None
            else "시작일과 같거나 이후여야 해요."
        )
        raise ApiError("validation_error", details=[ErrorDetail(field="ends_on", reason=reason)])

    rows = session.scalars(
        select(ScheduleOccurrence)
        .where(ScheduleOccurrence.schedule_id == schedule.id)
        .with_for_update()
    ).all()
    targets = [row for row in rows if row.status == "planned" and row.occurs_on >= apply_from]
    if body.title and body.title != schedule.title:
        # 제목은 일정에 하나뿐이라, 바꾸지 않을 회차에는 이전 제목을 남긴다.
        for row in rows:
            if row not in targets and row.title_override is None:
                row.title_override = schedule.title
        schedule.title = body.title
    if body.title:
        for row in targets:
            row.title_override = None
    if "start_time" in sent:
        schedule.start_time = body.start_time
        for row in targets:
            row.start_time = body.start_time
    if body.schedule_type and body.schedule_type != schedule.schedule_type:
        schedule.schedule_type = body.schedule_type
        for row in rows:  # 종류는 일정에 하나뿐이라 남은 예정 회차 모두의 알림이 바뀐다.
            if row.status == "planned":
                row.remind_at = remind_at_for(body.schedule_type, row.occurs_on, now)
    session.flush()

    rule_changed = new_rule != schedule.rrule
    schedule.rrule, schedule.ends_on = new_rule, new_end
    dropped = list(targets) if rule_changed else []
    if new_end and "ends_on" in sent:  # 종료일 뒤의 예정 회차를 지운다. 지난 회차는 남긴다.
        dropped += [
            row
            for row in rows
            if row.status == "planned"
            and row.occurs_on >= today
            and row.original_date > new_end
            and row not in dropped
        ]
    _delete_occurrences(session, dropped)
    if rule_changed:
        _generate(session, schedule, apply_from, now)
    elif schedule.rrule and "ends_on" in sent:
        _generate(session, schedule, schedule.generated_until + timedelta(days=1), now)
    session.commit()
    return _schedule_view(
        schedule,
        session.scalar(
            select(func.min(ScheduleOccurrence.occurs_on)).where(
                ScheduleOccurrence.schedule_id == schedule.id,
                ScheduleOccurrence.status == "planned",
                ScheduleOccurrence.occurs_on >= today,
            )
        ),
    )


def _delete_occurrences(session: Session, rows: Sequence[ScheduleOccurrence]) -> None:
    ids = [row.id for row in rows]
    session.execute(delete(ScheduleOccurrence).where(ScheduleOccurrence.id.in_(ids)))
    session.flush()


def delete_schedule(session: Session, pet: Pet, schedule_id: uuid.UUID) -> None:
    """회차를 모두 지운다. 연결했던 활동은 남는다."""
    session.delete(_owned_schedule(session, pet, schedule_id))
    session.commit()
