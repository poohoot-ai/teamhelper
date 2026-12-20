"""몸무게와 건강 메모의 저장과 조회."""

import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app.ai.schemas import ExtractedHealthNote
from app.auth.models import User
from app.chat.models import Message
from app.core.pagination import decode_cursor, encode_cursor
from app.core.schemas import CursorQuery, DateRangeQuery, Page
from app.health import schemas
from app.health.models import HealthNote, WeightMeasurement
from app.pets.models import Pet

MAX_WEIGHT_KG = Decimal(150)
_CENT = Decimal("0.01")


def to_kg(value: Decimal, unit: str) -> Decimal | None:
    """kg으로 바꾼다. 저장할 수 없는 값(0 이하, 150kg 초과)이면 None."""
    if not value.is_finite() or value > MAX_WEIGHT_KG * 1000:
        return None
    weight = (value / 1000 if unit == "g" else value).quantize(_CENT)
    return weight if 0 < weight <= MAX_WEIGHT_KG else None


@dataclass(frozen=True)
class SavedWeight:
    row: WeightMeasurement
    replaced_kg: Decimal | None


def save_weight_from_chat(
    session: Session,
    *,
    user: User,
    pet: Pet,
    weight_kg: Decimal,
    measured_on: date,
    raw_text: str,
    source_message_id: uuid.UUID,
) -> SavedWeight:
    """하루 1건만 둔다. 같은 날 다시 말하면 그날 값을 바꾼다."""
    # 같은 반려동물의 몸무게를 동시에 저장하지 못하게 잠근다.
    session.execute(select(Pet.id).where(Pet.id == pet.id).with_for_update())
    row = session.scalar(
        select(WeightMeasurement).where(
            WeightMeasurement.pet_id == pet.id, WeightMeasurement.measured_on == measured_on
        )
    )
    replaced = row.weight_kg if row else None
    if row is None:
        row = WeightMeasurement(user_id=pet.user_id, pet_id=pet.id, measured_on=measured_on)
        session.add(row)
    row.created_by = user.id
    row.weight_kg = weight_kg
    row.source = "chat"
    row.raw_text = raw_text[:200]
    row.medical_visit_id = None
    row.source_message_id = source_message_id
    session.flush()
    return SavedWeight(row, replaced)


def add_note_from_message(
    session: Session,
    *,
    user: User,
    pet: Pet,
    message: Message,
    item: ExtractedHealthNote,
    item_index: int,
    noted_on: date,
) -> HealthNote:
    note = HealthNote(
        user_id=pet.user_id,
        pet_id=pet.id,
        created_by=user.id,
        noted_on=noted_on,
        note_type=item.note_type,
        content=item.content,
        source_message_id=message.id,
        item_index=item_index,
    )
    session.add(note)
    session.flush()
    return note


def list_weights(session: Session, pet: Pet, period: DateRangeQuery) -> Page[schemas.Weight]:
    query = select(WeightMeasurement).where(WeightMeasurement.pet_id == pet.id)
    if period.date_from:
        query = query.where(WeightMeasurement.measured_on >= period.date_from)
    if period.date_to:
        query = query.where(WeightMeasurement.measured_on <= period.date_to)
    rows = session.scalars(query.order_by(WeightMeasurement.measured_on))
    items = [schemas.Weight.model_validate(row, from_attributes=True) for row in rows]
    return Page[schemas.Weight](items=items, next_cursor=None)


def list_notes(session: Session, pet: Pet, page: CursorQuery) -> Page[schemas.HealthNote]:
    query = select(HealthNote).where(HealthNote.pet_id == pet.id)
    if page.cursor:
        position = decode_cursor(page.cursor, date.fromisoformat)
        query = query.where(tuple_(HealthNote.noted_on, HealthNote.id) < position)
    rows = session.scalars(
        query.order_by(HealthNote.noted_on.desc(), HealthNote.id.desc()).limit(page.limit + 1)
    ).all()
    shown = rows[: page.limit]
    has_more = len(rows) > page.limit
    return Page[schemas.HealthNote](
        items=[schemas.HealthNote.model_validate(row, from_attributes=True) for row in shown],
        next_cursor=encode_cursor(shown[-1].noted_on.isoformat(), shown[-1].id)
        if has_more
        else None,
    )
