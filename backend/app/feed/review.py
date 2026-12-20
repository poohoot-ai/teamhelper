"""사진 검수와 그룹 제안 작업.

- 올린 순서대로 2장씩 검수하고, 실패한 2장만 다시 시도한다.
- 그룹은 사진별 요약만 비교해 정한다. 원본 사진을 AI에 다시 보내지 않는다.
- AI를 기다리는 동안에는 잠그지 않고, 결과를 저장할 때 잠근 뒤 상태를 다시 확인한다.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.errors import AiUnavailableError
from app.ai.interfaces import PHOTOS_PER_REVIEW
from app.ai.schemas import PhotoGrouping, PhotoInput, PhotoSummary, ProposedGroup
from app.chat.models import Message
from app.core.clock import KST
from app.core.config import get_settings
from app.core.jobs import JobContext, JobHandler
from app.feed.models import Photo, UploadBatch
from app.feed.proposal import ProposalGroup, read_proposal, write_proposal
from app.feed.saving import GroupToSave, save_groups
from app.feed.uploads import batch_photos, lock_conversation_of, request_grouping


def _batch(session: Session, payload: dict[str, Any], *, lock: bool = False) -> UploadBatch | None:
    """검수 중인 묶음만 준다. 그사이 취소했거나 이미 저장했으면 None."""
    query = select(UploadBatch).where(UploadBatch.id == uuid.UUID(payload["upload_batch_id"]))
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    batch = session.scalar(query)
    return batch if batch and batch.status == "reviewing" else None


def _pending_pair(session: Session, batch: UploadBatch, review_no: int) -> list[Photo]:
    last = review_no * PHOTOS_PER_REVIEW
    return list(
        session.scalars(
            select(Photo)
            .where(
                Photo.batch_id == batch.id,
                Photo.batch_position.between(last - PHOTOS_PER_REVIEW + 1, last),
                Photo.review_status == "pending",
            )
            .order_by(Photo.batch_position)
        )
    )


# --- 2장 검수 ---


def _review(session: Session, payload: dict[str, Any], context: JobContext) -> None:
    batch = _batch(session, payload)
    photos = _pending_pair(session, batch, payload["review_no"]) if batch else []
    if not photos:
        return
    summaries = context.ai.photo_reviewer.review(
        [
            PhotoInput(
                photo_id=photo.id,
                image=context.storage.read(photo.storage_key),
                mime_type=photo.mime_type,
            )
            for photo in photos
        ]
    )
    by_id = {summary.photo_id: summary for summary in summaries}
    if set(by_id) != {photo.id for photo in photos}:
        raise AiUnavailableError("review result does not match photos")

    batch = _batch(session, payload, lock=True)
    if batch is None:
        return
    threshold, now = get_settings().photo_confidence_threshold, datetime.now(UTC)
    for photo in photos:
        summary = by_id[photo.id]
        is_sure = summary.confidence >= threshold
        photo.review_status = "passed" if is_sure else "needs_check"
        photo.review_reason = None if is_sure else "low_confidence"
        photo.analysis = summary.model_dump(mode="json", exclude={"photo_id"})
        photo.reviewed_at = now
    session.flush()
    request_grouping(session, batch)


def _give_up_review(session: Session, payload: dict[str, Any]) -> None:
    """끝까지 실패해도 사진을 버리지 않는다. 보호자가 직접 나누게 한다."""
    batch = _batch(session, payload, lock=True)
    if batch is None:
        return
    for photo in _pending_pair(session, batch, payload["review_no"]):
        photo.review_status = "failed"
        photo.review_reason = "review_failed"
        photo.reviewed_at = datetime.now(UTC)
    session.flush()
    request_grouping(session, batch)


# --- 그룹 제안 ---


def _one_group(photos: Sequence[Photo], text: str | None) -> PhotoGrouping:
    ids = [photo.id for photo in photos]
    group = ProposedGroup(photo_ids=ids, label="올린 사진", content=text, uncertain=True)
    return PhotoGrouping(groups=[group])


def _message_text(session: Session, batch: UploadBatch) -> str | None:
    message = session.get(Message, batch.message_id) if batch.message_id else None
    return message.content or None if message else None


def _group(session: Session, payload: dict[str, Any], context: JobContext) -> None:
    batch = _batch(session, payload)
    if batch is None:
        return
    photos, text = batch_photos(session, batch), _message_text(session, batch)
    if any(photo.analysis is None for photo in photos):
        grouping = _one_group(photos, text)
    else:
        summaries = [PhotoSummary(photo_id=photo.id, **photo.analysis) for photo in photos]
        grouping = context.ai.photo_grouper.group(summaries, text)
        grouped = [photo_id for group in grouping.groups for photo_id in group.photo_ids]
        if sorted(grouped) != sorted(photo.id for photo in photos):
            raise AiUnavailableError("groups do not match photos")
    _propose(session, payload, grouping)


def _give_up_group(session: Session, payload: dict[str, Any]) -> None:
    batch = _batch(session, payload)
    if batch:
        text = _message_text(session, batch)
        _propose(session, payload, _one_group(batch_photos(session, batch), text))


def _propose(session: Session, payload: dict[str, Any], grouping: PhotoGrouping) -> None:
    """상황이 하나로 분명하면 바로 저장하고, 아니면 제안만 남기고 확인을 기다린다."""
    batch = _batch(session, payload)
    conversation = lock_conversation_of(session, batch) if batch else None
    batch = _batch(session, payload, lock=True)
    if batch is None:
        return
    photos = {photo.id: photo for photo in batch_photos(session, batch)}
    message = session.get(Message, batch.message_id) if batch.message_id else None
    posted_at = message.created_at if message else batch.created_at

    proposal = read_proposal(batch)
    by_key: dict[str, ProposalGroup] = {}
    for number, group in enumerate(grouping.groups, start=1):
        # 활동은 보호자가 글로 말한 것만 인정한다. 사진만 보고 활동을 만들지 않는다.
        shared = by_key.get(group.activity_key) if group.activity_key else None
        spoken = next(
            (
                item
                for item in proposal.activities
                if item.activity_type == group.activity_type and not item.in_group
            ),
            None,
        )
        if shared and shared.activity_type == group.activity_type:
            kind, day = shared.activity_type, shared.activity_date
            source = shared.activity_date_source
        elif spoken:
            spoken.in_group = True
            kind, day = spoken.activity_type, spoken.occurred_on
            source = "user" if day else "posting_default"
        else:
            kind, day, source = None, None, "posting_default"
        proposed = ProposalGroup(
            group_no=number,
            label=group.label,
            photo_ids=group.photo_ids,
            content=group.content,
            activity_type=kind,
            activity_key=(group.activity_key or f"g{number}") if kind else None,
            activity_date=day or posted_at.astimezone(KST).date(),
            activity_date_source=source,
            uncertain=group.uncertain,
        )
        if proposed.activity_key:
            by_key.setdefault(proposed.activity_key, proposed)
        proposal.groups.append(proposed)

    batch.proposed_group_count = len(proposal.groups)
    is_clear = len(proposal.groups) == 1 and not proposal.groups[0].uncertain
    if is_clear and all(photo.review_status == "passed" for photo in photos.values()):
        only = proposal.groups[0]
        group_to_save = GroupToSave(
            photos=[photos[photo_id] for photo_id in only.photo_ids],
            content=only.content,
            activity_type=only.activity_type,
            activity_key=only.activity_key,
            activity_date=only.activity_date,
        )
        batch.was_corrected = False
        save_groups(session, batch.user_id, batch, proposal, [group_to_save], conversation)
        return
    write_proposal(batch, proposal)
    batch.status = "awaiting_confirmation"
    session.flush()


PHOTO_REVIEW = JobHandler(run=_review, give_up=_give_up_review)
PHOTO_GROUP = JobHandler(run=_group, give_up=_give_up_group)
