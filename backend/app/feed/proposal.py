"""upload_batches.proposal에 두는 값 (DB 설계서 6.2). 저장하거나 취소하면 지운다.

설계서의 groups에 활동일 출처와 activity_key를 더했고, 사진을 기다리는 동안 글에서 확인한
활동을 activities에 잠시 둔다.
"""

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.ai.schemas import ExtractedActivity
from app.core.schemas import ActivityType
from app.feed.models import UploadBatch


class SpokenActivity(ExtractedActivity):
    # 어느 사진 그룹의 활동인지 정해졌는지. 끝까지 못 정하면 글 게시물로 저장한다.
    in_group: bool = False


class ProposalGroup(BaseModel):
    group_no: int
    label: str
    photo_ids: list[uuid.UUID]
    content: str | None
    activity_type: ActivityType | None
    activity_key: str | None
    activity_date: date
    activity_date_source: Literal["user", "posting_default"]
    uncertain: bool


class Proposal(BaseModel):
    groups: list[ProposalGroup] = Field(default_factory=list)
    activities: list[SpokenActivity] = Field(default_factory=list)


def read_proposal(batch: UploadBatch) -> Proposal:
    return Proposal.model_validate(batch.proposal or {})


def write_proposal(batch: UploadBatch, proposal: Proposal) -> None:
    batch.proposal = proposal.model_dump(mode="json")
