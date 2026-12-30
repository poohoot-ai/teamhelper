"""건강 프로필 저장과 몸무게·건강 메모·진료 기록의 수정·삭제 (API-041~051)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.core.errors import ApiError
from app.health import schemas
from app.health.models import HealthNote, HealthProfile, MedicalVisit, WeightMeasurement
from app.health.visits import visit_view
from app.pets.models import Pet


def _owned[T: (HealthNote, MedicalVisit, WeightMeasurement)](
    session: Session, model: type[T], pet: Pet, row_id: uuid.UUID
) -> T:
    row = session.scalar(
        select(model).where(model.id == row_id, model.pet_id == pet.id).with_for_update()
    )
    if row is None:
        raise ApiError("not_found")
    return row


# --- 건강 프로필 ---


def read_profile(session: Session, pet: Pet) -> schemas.HealthProfile:
    """저장한 적이 없으면 모두 미기록(null)이다."""
    row = session.get(HealthProfile, pet.id)
    if row is None:
        return schemas.HealthProfile()
    return schemas.HealthProfile.model_validate(row, from_attributes=True)


def save_profile(session: Session, pet: Pet, body: schemas.HealthProfile) -> schemas.HealthProfile:
    """전체를 바꾼다. 보내지 않은 값은 미기록이 된다."""
    session.execute(select(Pet.id).where(Pet.id == pet.id).with_for_update())
    row = session.get(HealthProfile, pet.id, populate_existing=True)
    if row is None:
        row = HealthProfile(pet_id=pet.id, user_id=pet.user_id)
        session.add(row)
    for name, value in body.model_dump().items():
        setattr(row, name, value)
    session.commit()
    return body


# --- 몸무게 ---


def update_weight(
    session: Session, pet: Pet, weight_id: uuid.UUID, body: schemas.WeightUpdate
) -> schemas.Weight:
    """하루 1건이므로 다른 기록이 있는 날짜로는 옮길 수 없다. 덮어쓰지 않는다."""
    # 챗봇이 같은 날 몸무게를 동시에 저장하지 못하게 반려동물을 먼저 잠근다.
    session.execute(select(Pet.id).where(Pet.id == pet.id).with_for_update())
    row = _owned(session, WeightMeasurement, pet, weight_id)
    if body.measured_on and body.measured_on != row.measured_on:
        taken = session.scalar(
            select(WeightMeasurement.id).where(
                WeightMeasurement.pet_id == pet.id,
                WeightMeasurement.measured_on == body.measured_on,
            )
        )
        if taken:
            raise ApiError("weight_date_conflict")
        row.measured_on = body.measured_on
    if body.weight_kg is not None:
        row.weight_kg = body.weight_kg
    session.commit()
    return schemas.Weight.model_validate(row, from_attributes=True)


def delete_weight(session: Session, pet: Pet, weight_id: uuid.UUID) -> None:
    session.delete(_owned(session, WeightMeasurement, pet, weight_id))
    session.commit()


# --- 건강 메모 ---


def update_note(
    session: Session, pet: Pet, note_id: uuid.UUID, body: schemas.HealthNoteUpdate
) -> schemas.HealthNote:
    """진료 기록과 연결해도 병원 방문 횟수는 늘지 않는다."""
    row = _owned(session, HealthNote, pet, note_id)
    if body.medical_visit_id:
        _owned(session, MedicalVisit, pet, body.medical_visit_id)
    for name, value in body.model_dump(exclude_unset=True).items():
        setattr(row, name, value)
    session.commit()
    return schemas.HealthNote.model_validate(row, from_attributes=True)


def delete_note(session: Session, pet: Pet, note_id: uuid.UUID) -> None:
    session.delete(_owned(session, HealthNote, pet, note_id))
    session.commit()


# --- 진료 기록 ---


def update_visit(
    session: Session, pet: Pet, visit_id: uuid.UUID, body: schemas.MedicalVisitUpdate
) -> schemas.MedicalVisit:
    """진료일을 바꿔도 연결된 병원 활동의 날짜는 그대로이다."""
    row = _owned(session, MedicalVisit, pet, visit_id)
    changes = body.model_dump(exclude_unset=True, mode="python")
    if "hospital_name" in changes:
        changes["hospital_name"] = changes["hospital_name"] or None
    for name, value in changes.items():
        setattr(row, name, value)
    session.commit()
    return visit_view(session, row)


def delete_visit(
    session: Session, pet: Pet, visit_id: uuid.UUID, delete_activity: bool | None
) -> None:
    """건강 메모와 몸무게는 남고 연결만 풀린다. 병원 활동을 함께 지울지는 보호자가 고른다."""
    row = _owned(session, MedicalVisit, pet, visit_id)
    activity_id = row.activity_id
    if activity_id and delete_activity is None:
        raise ApiError("activity_delete_choice_required")
    session.delete(row)
    session.flush()
    if activity_id and delete_activity:
        activity = session.get(Activity, activity_id, with_for_update=True)
        used = session.scalar(
            select(MedicalVisit.id).where(MedicalVisit.activity_id == activity_id).limit(1)
        )
        if activity and used is None:
            session.delete(activity)
    session.commit()
