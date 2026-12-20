"""정해진 사진 그룹을 게시물과 활동으로 저장한다. 자동 저장과 보호자 확인이 함께 쓴다."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app.activities.models import Activity
from app.ai.schemas import ExtractedActivity
from app.chat import cards
from app.chat.follow_up import ask_follow_up
from app.chat.models import Conversation, Message
from app.chat.replies import add_reply
from app.core.clock import KST
from app.core.schemas import ActivityType
from app.feed.models import FeedPost, FeedPostTag, Photo, UploadBatch
from app.feed.proposal import Proposal

_TITLES: dict[ActivityType, str] = {
    "walk": "산책",
    "vet": "병원 방문",
    "grooming": "미용",
    "other": "활동",
}


@dataclass(frozen=True)
class GroupToSave:
    photos: Sequence[Photo]
    content: str | None
    activity_type: ActivityType | None
    activity_key: str | None
    activity_date: date
    tags: Sequence[str] = field(default_factory=tuple)


class _Saver:
    def __init__(
        self, session: Session, created_by: uuid.UUID, batch: UploadBatch, proposal: Proposal
    ) -> None:
        self._session = session
        self._created_by = created_by
        self._batch = batch
        # 확인하기 전에 대화를 지웠으면 메시지가 없다. 그래도 사진은 저장할 수 있다.
        self._message = session.get(Message, batch.message_id) if batch.message_id else None
        self.posted_at = self._message.created_at if self._message else batch.created_at
        self._posted_day = self.posted_at.astimezone(KST).date()
        self._spoken_dates = {
            group.activity_date for group in proposal.groups if group.activity_date_source == "user"
        }
        self.activities: list[Activity] = []
        self.posts: list[FeedPost] = []

    def date_source(self, day: date) -> str:
        """보호자가 말하거나 고른 날짜인지, 보낸 날을 그대로 쓴 것인지 구분한다."""
        is_default = day == self._posted_day and day not in self._spoken_dates
        return "posting_default" if is_default else "user"

    def add_activity(
        self,
        kind: ActivityType,
        day: date,
        source: str,
        spoken: ExtractedActivity | None,
        fallback_text: str | None,
    ) -> Activity:
        activity = Activity(
            user_id=self._batch.user_id,
            pet_id=self._batch.pet_id,
            created_by=self._created_by,
            activity_type=kind,
            title=spoken.title if spoken else _TITLES[kind],
            description=spoken.description if spoken else None,
            raw_text=self._message.content if self._message else fallback_text or "",
            occurred_on=day,
            date_source=source,
            time_of_day=spoken.time_of_day if spoken else None,
            occurred_time=spoken.occurred_time if spoken else None,
            posted_at=self.posted_at,
            input_source=self._message.input_source if self._message else "text",
            source_message_id=self._batch.message_id,
            item_index=len(self.activities),
        )
        self._session.add(activity)
        self._session.flush()
        self.activities.append(activity)
        return activity

    def add_post(
        self, content: str | None, day: date, source: str, activity: Activity | None
    ) -> FeedPost:
        post = FeedPost(
            user_id=self._batch.user_id,
            pet_id=self._batch.pet_id,
            activity_id=activity.id if activity else None,
            content=content,
            activity_date=day,
            activity_date_source=source,
            created_by=self._created_by,
            posted_at=self.posted_at,
            source_message_id=self._batch.message_id,
            item_index=len(self.posts),
        )
        self._session.add(post)
        self._session.flush()
        self.posts.append(post)
        return post


def save_groups(
    session: Session,
    created_by: uuid.UUID,
    batch: UploadBatch,
    proposal: Proposal,
    groups: Sequence[GroupToSave],
    conversation: Conversation | None,
) -> list[FeedPost]:
    """묶음을 잠근 채로 부른다. 부른 쪽의 트랜잭션에서 모두 함께 저장된다."""
    saver = _Saver(session, created_by, batch, proposal)
    now = datetime.now(UTC)
    spoken = list(proposal.activities)
    by_key: dict[str, Activity] = {}
    photo_posts: list[FeedPost] = []

    for group in groups:
        source = saver.date_source(group.activity_date)
        activity = by_key.get(group.activity_key) if group.activity_key else None
        if group.activity_type is None:
            activity = None
        elif activity is None:
            match = next(
                (item for item in spoken if item.activity_type == group.activity_type), None
            )
            if match:
                spoken.remove(match)
            activity = saver.add_activity(
                group.activity_type, group.activity_date, source, match, group.content
            )
            if group.activity_key:
                by_key[group.activity_key] = activity
        post = saver.add_post(group.content, group.activity_date, source, activity)
        photo_posts.append(post)
        session.add_all(
            FeedPostTag(post_id=post.id, tag=tag, origin="manual") for tag in group.tags
        )
        for position, photo in enumerate(group.photos, start=1):
            photo.post_id = post.id
            photo.position = position
            photo.analysis = None  # 저장한 사진에는 AI의 추정값을 남기지 않는다.
            photo.review_status = "passed"
            photo.review_reason = None
            photo.reviewed_at = photo.reviewed_at or now

    # 글에서 말했지만 어느 사진 그룹에도 넣지 못한 활동은 잃어버리지 않고 글로 남긴다.
    for item in spoken:
        if item.in_group:  # 제안했지만 보호자가 그룹에서 뺐다.
            continue
        day = item.occurred_on or saver.posted_at.astimezone(KST).date()
        source = "user" if item.occurred_on else "posting_default"
        activity = saver.add_activity(item.activity_type, day, source, item, None)
        saver.add_post(item.description or item.title, day, source, activity)

    batch.status = "completed"
    batch.completed_at = now
    batch.proposal = None
    session.flush()
    if conversation:
        _reply(session, conversation, saver, now)
    return photo_posts


def _reply(session: Session, conversation: Conversation, saver: _Saver, now: datetime) -> None:
    replies = [cards.saved_activity(activity) for activity in saver.activities]
    replies += [
        cards.saved_post(post.id, post.activity_date, post.activity_date_source)
        for post in saver.posts
        if post.activity_id is None
    ]
    question = ask_follow_up(conversation, saver.activities)
    if question:
        replies.append(question)
    add_reply(session, conversation, replies, after=max(now, conversation.last_message_at or now))
