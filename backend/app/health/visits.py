"""진료 기록 저장과 조회 (API-049, 055, 095).

진료 기록은 보호자가 승인하거나 직접 입력할 때만 만든다. 통계는 진료 기록이 아니라
연결된 병원 활동을 세므로, 저장할 때 같은 방문의 활동에 연결하거나 활동을 1건 만든다.
"""

from datetime import UTC, date, datetime

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.auth.models import User
from app.core.errors import ApiError, ErrorDetail
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import CursorQuery, Page, Ref
from app.health import schemas
from app.health.models import MedicalVisit, WeightMeasurement
from app.pets.models import Pet

VET_TITLE = "병원 방문"


def same_day_vet_activities(session: Session, pet: Pet, day: date) -> list[Activity]:
    """같은 방문일 수 있는 병원 활동(같은 날)."""
    return list(
        session.scalars(
            select(Activity)
            .where(
                Activity.pet_id == pet.id,
                Activity.activity_type == "vet",
                Activity.occurred_on == day,
            )
            .order_by(Activity.id)
        )
    )


def duplicate_visits(
    session: Session, pet: Pet, day: date, hospital_name: str | None
) -> list[MedicalVisit]:
    """같은 날·같은 병원 진료 기록. 병원 이름을 모르면 같은 병원인지 알 수 없어 찾지 않는다."""
    if hospital_name is None:
        return []
    return list(
        session.scalars(
            select(MedicalVisit)
            .where(
                MedicalVisit.pet_id == pet.id,
                MedicalVisit.visited_on == day,
                MedicalVisit.hospital_name == hospital_name,
            )
            .order_by(MedicalVisit.id)
        )
    )


def _choose_activity(
    session: Session, user: User, pet: Pet, body: schemas.MedicalApproval, now: datetime
) -> Activity:
    candidates = same_day_vet_activities(session, pet, body.visited_on)
    if body.visit_choice == "same_visit":
        chosen = session.scalar(
            select(Activity).where(Activity.id == body.activity_id, Activity.pet_id == pet.id)
        )
        if chosen is None:
            raise ApiError("not_found")
        if chosen not in candidates:
            raise ApiError(
                "validation_error",
                details=[
                    ErrorDetail(field="activity_id", reason="진료일의 병원 활동을 골라 주세요.")
                ],
            )
        return chosen
    if candidates and body.visit_choice is None:
        # 자동으로 합치지 않는다. 화면이 후보를 보여주고 보호자가 고르게 한다.
        raise ApiError(
            "same_visit_choice_required",
            details=[ErrorDetail(field="activity_id", reason=str(row.id)) for row in candidates],
        )
    activity = Activity(
        user_id=pet.user_id,
        pet_id=pet.id,
        created_by=user.id,
        activity_type="vet",
        title=VET_TITLE,
        raw_text=None,
        occurred_on=body.visited_on,
        date_source="document",
        posted_at=now,
        input_source="document",
    )
    session.add(activity)
    session.flush()
    return activity


def _save_weight(
    session: Session, user: User, pet: Pet, visit: MedicalVisit, body: schemas.MedicalApproval
) -> None:
    """진료일의 몸무게로도 저장한다. 그날 기록이 있으면 바꾼다(하루 1건)."""
    if body.weight_kg is None:
        return
    row = session.scalar(
        select(WeightMeasurement).where(
            WeightMeasurement.pet_id == pet.id, WeightMeasurement.measured_on == body.visited_on
        )
    )
    if row is None:
        row = WeightMeasurement(user_id=pet.user_id, pet_id=pet.id, measured_on=body.visited_on)
        session.add(row)
    row.created_by = user.id
    row.weight_kg = body.weight_kg
    row.source = "document"
    row.raw_text = None
    row.source_message_id = None
    row.medical_visit_id = visit.id


def save_visit(
    session: Session,
    user: User,
    pet: Pet,
    body: schemas.MedicalApproval,
    entry_method: str,
) -> MedicalVisit:
    """진료 기록, 병원 활동, 몸무게를 한 트랜잭션으로 저장한다. run_once 안에서 부른다."""
    # 같은 반려동물의 진료 기록을 동시에 저장해 활동이 두 번 생기지 않게 잠근다.
    session.execute(select(Pet.id).where(Pet.id == pet.id).with_for_update())
    if not body.acknowledge_duplicate and duplicate_visits(
        session, pet, body.visited_on, body.hospital_name
    ):
        raise ApiError("duplicate_visit")
    now = datetime.now(UTC)
    activity = _choose_activity(session, user, pet, body, now)
    visit = MedicalVisit(
        user_id=pet.user_id,
        pet_id=pet.id,
        created_by=user.id,
        activity_id=activity.id,
        visited_on=body.visited_on,
        hospital_name=body.hospital_name,
        visit_type=body.visit_type,
        summary=body.summary,
        items=[item.model_dump(mode="json") for item in body.items],
        document_type=body.document_type,
        entry_method=entry_method,
        approved_at=now,
    )
    session.add(visit)
    session.flush()
    _save_weight(session, user, pet, visit, body)
    session.flush()
    return visit


def visit_view(session: Session, visit: MedicalVisit) -> schemas.MedicalVisit:
    activity = session.get(Activity, visit.activity_id) if visit.activity_id else None
    return schemas.MedicalVisit(
        id=visit.id,
        activity=Ref(type="activity", id=activity.id, date=activity.occurred_on)
        if activity
        else None,
        visited_on=visit.visited_on,
        hospital_name=visit.hospital_name,
        visit_type=visit.visit_type,
        summary=visit.summary,
        items=visit.items,
        document_type=visit.document_type,
        entry_method=visit.entry_method,
        approved_at=visit.approved_at,
    )


def list_visits(session: Session, pet: Pet, page: CursorQuery) -> Page[schemas.MedicalVisit]:
    """승인한 진료 기록을 진료일 최신순으로 준다."""
    query = select(MedicalVisit).where(MedicalVisit.pet_id == pet.id)
    if page.cursor:
        position = decode_cursor(page.cursor, date.fromisoformat)
        query = query.where(tuple_(MedicalVisit.visited_on, MedicalVisit.id) < position)
    rows = session.scalars(
        query.order_by(MedicalVisit.visited_on.desc(), MedicalVisit.id.desc()).limit(page.limit + 1)
    ).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    return Page[schemas.MedicalVisit](
        items=[visit_view(session, row) for row in shown],
        next_cursor=encode_cursor(shown[-1].visited_on.isoformat(), shown[-1].id)
        if has_more
        else None,
    )
