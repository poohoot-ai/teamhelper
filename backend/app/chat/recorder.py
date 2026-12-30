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
from app.ai.extraction import questions
from app.ai.extraction.safety import examine
from app.ai.intent import protected_input
from app.ai.interfaces import AiServices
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
from app.schedules.medication import medicate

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


def _medical_boundary(text: str, pet_name: str) -> str | None:
    """진료 여부를 묻는 한 문장과 자료 밖의 일반 질문만 따로 안내한다."""
    value = re.sub(r"\s+", "", text).rstrip("？?.")
    if re.search(r"[?!。？,.]|산책|미용|다녀왔|처방받|몸무게|체중|먹었|삼켰", value):
        return None
    if re.search(r"(?:약(?:을|도)?(?:먹|복용|투여)|투약|복약|복용)", value) and re.search(
        r"어야|여야|해야|해도|먹어도|될까|건가|는지|궁금|해줄까|하냐|맞아|맞는지", value
    ):
        return "투약 기록이나 복약 알림을 만들지 않았어요. 복약이 필요한지는 수의사와 상담해 주세요."
    if re.search(r"(?:약|복용).*알[람림]", value) and re.search(
        r"지(?:는|도)?(?:마|말|않)|는지|여부|궁금|냐고|건가|일까|바꾸면안", value
    ):
        return "복약 알림은 바꾸지 않았어요. 받은 알림에서 다음 예정 시각을 확인해 주세요."
    patient = rf"(?:(?:우리|저희|내|제)(?:집)?)?(?:개|강아지|고양이|반려견|반려묘|아이|애|{re.escape(pet_name)})"
    disease = r"(?:[이그저]병|[가-힣]{0,12}(?:질환|탈구|당뇨병?|염|감기|증후군|질병))"
    if re.fullmatch(
        rf"(?:{patient}(?:이|가|는|도|은)?)?(?:혹시)?{disease}"
        r"(?:에걸린걸까|이야|야|인가요|일까|인가|맞아|이에요|예요|같아|인지알려줘)", value,
    ) or re.search(r"진단해|처방해|약추천|약(?:을)?얼마나|투약량|약용량", value):
        return "개별 진단이나 처방, 약의 양은 동물병원에서 수의사와 상담해 주세요."
    if (re.search(r"증상|질병|질환|질환명|병명|증후군|예방법|증세|징후", value)
            and re.search(r"[?？]|알려|뭐|무엇|정보|궁금|어떤|설명", text)
            and not questions(text, ["food", "disease"])):
        return "이 질문에 맞는 검토 자료를 찾지 못했어요. 증상이 걱정되시면 수의사와 상담해 주세요."
    return None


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
        text = self._message.content
        # 급한 섭취 경고를 알림 등록이나 질문 안내로 대체하지 않는다.
        if not examine(text, self._pet.name).findings:
            reminders = []
            if re.search(r"약|복용", text):
                protected_input(text, context)
                reminders = medicate(
                    self._session, user=self._user, pet=self._pet, message=self._message,
                    today=self._today, now=self._now,
                )
                self._result.cards.extend(reminders)
                if reminders and not re.search(
                    r"산책|병원|미용|체중|몸무게|기침|설사|구토|재채기|먹었|먹였|줬|투약했|복용했|[?？]", text
                ):
                    return self._result
            if not reminders and (advice := _medical_boundary(text, self._pet.name)):
                self._notice(advice)
                return self._result
        extraction = ai.record_extractor.extract(text, context)
        if target and extraction.answers_open_question:
            self._answer_follow_up(target, extraction)
        self._save(extraction, ai)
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
