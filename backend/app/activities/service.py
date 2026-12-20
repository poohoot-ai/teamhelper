"""활동 저장. 활동 1번이 1행이며 통계의 유일한 근거이다."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.schemas import ExtractedActivity
from app.auth.models import User
from app.chat.models import Message
from app.core.clock import KST
from app.pets.models import Pet


def add_from_message(
    session: Session,
    *,
    user: User,
    pet: Pet,
    message: Message,
    item: ExtractedActivity,
    item_index: int,
    posted_at: datetime,
) -> Activity:
    """날짜를 말하지 않았으면 게시일을 넣고 출처를 남긴다. 시간대는 추측하지 않는다."""
    activity = Activity(
        user_id=pet.user_id,
        pet_id=pet.id,
        created_by=user.id,
        activity_type=item.activity_type,
        title=item.title,
        description=item.description,
        raw_text=message.content,
        occurred_on=item.occurred_on or posted_at.astimezone(KST).date(),
        date_source="user" if item.occurred_on else "posting_default",
        time_of_day=item.time_of_day,
        occurred_time=item.occurred_time,
        posted_at=posted_at,
        input_source=message.input_source,
        source_message_id=message.id,
        item_index=item_index,
    )
    session.add(activity)
    session.flush()
    return activity
