"""피드 게시물 저장."""

from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.feed.models import FeedPost


def add_text_post(session: Session, activity: Activity, content: str) -> FeedPost:
    """사진 없이 글로 남긴 활동의 게시물. 활동과 같은 트랜잭션에서 저장한다."""
    post = FeedPost(
        user_id=activity.user_id,
        pet_id=activity.pet_id,
        activity_id=activity.id,
        content=content,
        activity_date=activity.occurred_on,
        activity_date_source=activity.date_source,
        created_by=activity.created_by,
        posted_at=activity.posted_at,
        source_message_id=activity.source_message_id,
        item_index=activity.item_index,
    )
    session.add(post)
    session.flush()
    return post
