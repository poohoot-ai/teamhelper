"""보호자의 글 하나를 기록으로 바꾼다.

명확한 내용은 저장하고, 단위가 없는 몸무게처럼 모호한 값만 되묻는다. 질문은 한 번에 하나만 한다.
여기서는 commit하지 않는다. 메시지와 기록은 run_once가 한 트랜잭션으로 저장한다.
"""

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activities import service as activities
from app.activities.models import Activity
from app.ai.interfaces import AiServices, MessageAnalyzer
from app.ai.schemas import ExtractedActivity, RecordContext, RecordExtraction
from app.auth.models import User
from app.chat import cards
from app.chat.follow_up import ask_follow_up
from app.chat.guidance import guide
from app.chat.models import Conversation, Message
from app.chat.schemas import Card, Source
from app.core.clock import KST
from app.feed import service as feed
from app.feed import uploads
from app.feed.models import UploadBatch
from app.health import service as health
from app.pets.models import Pet

_UNIT_ANSWER = re.compile(
    r"\s*(?P<unit>kg|킬로그램|킬로|키로|g|그램)\s*(?:이야|이에요|예요|야|요|입니다)?\s*[.!]?\s*",
    re.IGNORECASE,
)
_GRAM = {"g", "그램"}


@dataclass
class Recorded:
    cards: list[Card] = field(default_factory=list)
    intents: list[str] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)


class Recorder:
    def __init__(
        self,
        session: Session,
        *,
        user: User,
        pet: Pet,
        conversation: Conversation,
        message: Message,
        now: datetime,
        batch: UploadBatch | None = None,
    ) -> None:
        self._session = session
        self._user = user
        self._pet = pet
        self._conversation = conversation
        self._message = message
        self._now = now
        self._batch = batch
        self._today = now.astimezone(KST).date()
        self._result = Recorded()

    def record(self, ai: AiServices) -> Recorded:
        pending, follow_up = self._conversation.pending_payload, self._conversation.follow_up
        # 답을 받았든 다른 이야기를 했든 이전 질문은 여기서 끝난다. 같은 질문을 되풀이하지 않는다.
        self._conversation.state = "idle"
        self._conversation.pending_payload = None
        self._conversation.follow_up = None

        if (
            pending
            and not self._batch
            and (answer := _UNIT_ANSWER.fullmatch(self._message.content))
        ):
            self._save_pending_weight(pending, answer["unit"].lower())
            return self._result

        if self._batch:
            self._result.cards.append(cards.photo_review(self._batch.id))
            if not self._message.content:  # 사진만 보냈다.
                uploads.hold_activities(self._session, self._batch, [])
                return self._result

        target = self._follow_up_target(follow_up)
        context = RecordContext(
            today=self._today,
            pet_name=self._pet.name,
            species=self._pet.species,
            open_question=follow_up["question"] if follow_up and target else None,
        )
        extractor = ai.record_extractor
        notices: list[str] = []
        if isinstance(extractor, MessageAnalyzer):
            analysis = extractor.analyze(self._message.content, context)
            extraction = analysis.record
            notices = analysis.notices_for_upload() if self._batch else analysis.questions
        else:
            # 기존 RecordExtractor 대역과 호환한다. 장애를 잡아 모의 추출로 바꾸지 않는다.
            extraction = extractor.extract(self._message.content, context)
        if target and extraction.answers_open_question:
            self._answer_follow_up(target, extraction)
        self._save(extraction, ai)
        for notice in notices:
            if extraction.weight and not extraction.weight.unit and "단위" in notice:
                continue  # 상태와 함께 발행한 단위 질문을 중복하지 않는다.
            self._notice(notice)
        if not self._result.cards:
            self._notice("산책, 병원, 미용, 건강 메모, 몸무게를 글로 남길 수 있어요.")
        return self._result

    # --- 되묻기와 후속 질문의 답 ---

    def _save_pending_weight(self, pending: dict, unit: str) -> None:
        fields = pending["fields"]
        self._save_weight(
            Decimal(fields["value"]),
            "g" if unit in _GRAM else "kg",
            date.fromisoformat(fields["measured_on"]),
            is_default_day=fields["is_default_day"],
            raw_text=f"{fields['raw_text']} → {self._message.content}",
        )

    def _follow_up_target(self, follow_up: dict | None) -> Activity | None:
        if not follow_up:
            return None
        return self._session.scalar(
            select(Activity).where(
                Activity.id == follow_up["target"]["id"], Activity.pet_id == self._pet.id
            )
        )

    def _answer_follow_up(self, target: Activity, extraction: RecordExtraction) -> None:
        """새 기록을 만들지 않고 방금 저장한 활동을 보충한다."""
        answer = self._message.content
        target.description = f"{target.description}\n{answer}" if target.description else answer
        self._session.flush()
        self._result.intents.append("follow_up_answer")
        self._result.cards.append(cards.saved_activity(target, updated=True))
        # "30분 산책했어"처럼 같은 활동을 다시 말해도 한 번 더 세지 않는다.
        extraction.activities = [
            item for item in extraction.activities if item.activity_type != target.activity_type
        ]

    # --- 저장 ---

    def _save(self, extraction: RecordExtraction, ai: AiServices) -> None:
        saved = self._save_activities(extraction.activities)
        self._save_notes(extraction)
        if extraction.weight:
            weight = extraction.weight
            self._result.intents.append("weight")
            day = weight.measured_on or self._today
            if day > self._today:
                self._future_notice()
            elif weight.unit is None:
                self._ask_unit(weight.value, day, weight.measured_on is None)
            else:
                self._save_weight(
                    weight.value,
                    weight.unit,
                    day,
                    is_default_day=weight.measured_on is None,
                    raw_text=self._message.content,
                )
        if extraction.questions:
            self._result.intents.append("question")
        for topic in extraction.questions:
            guidance = guide(
                self._session,
                ai.embedder,
                pet=self._pet,
                message=self._message,
                question=topic,
                today=self._today,
            )
            self._result.cards += guidance.cards
            self._result.sources += guidance.sources
        question = ask_follow_up(self._conversation, saved)
        if question:
            self._result.cards.append(question)

    def _save_activities(self, items: list[ExtractedActivity]) -> list[Activity]:
        saved: list[Activity] = []
        past = [item for item in items if not self._is_future(item.occurred_on)]
        if len(past) < len(items):
            self._future_notice()
        if self._batch:
            # 사진과 함께 보낸 활동은 사진 그룹이 정해진 뒤 게시물과 함께 저장한다.
            uploads.hold_activities(self._session, self._batch, past)
            if past:
                self._result.intents.append("activity")
            return []
        for index, item in enumerate(past):
            activity = activities.add_from_message(
                self._session,
                user=self._user,
                pet=self._pet,
                message=self._message,
                item=item,
                item_index=index,
                posted_at=self._now,
            )
            # 활동이 여러 개면 같은 글을 되풀이하지 않고 각 활동의 내용을 쓴다.
            content = self._message.content if len(past) == 1 else item.description or item.title
            feed.add_text_post(self._session, activity, content)
            saved.append(activity)
            self._result.cards.append(cards.saved_activity(activity))
        if saved:
            self._result.intents.append("activity")
        return saved

    def _save_notes(self, extraction: RecordExtraction) -> None:
        for index, item in enumerate(extraction.health_notes):
            if self._is_future(item.noted_on):
                self._future_notice()
                continue
            note = health.add_note_from_message(
                self._session,
                user=self._user,
                pet=self._pet,
                message=self._message,
                item=item,
                item_index=index,
                noted_on=item.noted_on or self._today,
            )
            self._result.cards.append(cards.saved_note(note, item.noted_on is None))
            if "health_note" not in self._result.intents:
                self._result.intents.append("health_note")

    def _save_weight(
        self, value: Decimal, unit: str, day: date, *, is_default_day: bool, raw_text: str
    ) -> None:
        if "weight" not in self._result.intents:
            self._result.intents.append("weight")
        weight_kg = health.to_kg(value, unit)
        if weight_kg is None:
            self._notice("몸무게 값을 확인해 주세요.", "0kg보다 크고 150kg 이하여야 해요.")
            return
        saved = health.save_weight_from_chat(
            self._session,
            user=self._user,
            pet=self._pet,
            weight_kg=weight_kg,
            measured_on=day,
            raw_text=raw_text,
            source_message_id=self._message.id,
        )
        self._result.cards.append(cards.saved_weight(saved, is_default_day))

    # --- 질문과 안내 ---

    def _ask_unit(self, value: Decimal, day: date, is_default_day: bool) -> None:
        self._conversation.state = "awaiting_clarification"
        self._conversation.pending_payload = {
            "type": "weight",
            "fields": {
                "value": str(value),
                "measured_on": day.isoformat(),
                "is_default_day": is_default_day,
                "raw_text": self._message.content[:150],
            },
            "missing": ["unit"],
            "source_message_id": str(self._message.id),
        }
        self._result.cards.append(cards.ask_weight_unit(value))

    def _is_future(self, day: date | None) -> bool:
        return day is not None and day > self._today

    def _future_notice(self) -> None:
        self._notice("앞으로의 일정은 아직 저장할 수 없어요.")

    def _notice(self, title: str, body: str | None = None) -> None:
        card = cards.notice(title, body)
        if card not in self._result.cards:
            self._result.cards.append(card)
