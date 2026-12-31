"""담당별 근거 대조와 팀 RecordExtraction 변환. DB에는 접근하지 않는다."""

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.ai.errors import AiUnavailableError
from app.ai.schemas import (
    ExtractedActivity, ExtractedHealthNote, ExtractedWeight,
    RecordExtraction, TimeOfDay,
)

from .evidence import Activity, EvidenceSet, Note, Weight
from .facts import activities as completed_activities
from .safety import Unclear, clauses, examine, literal, phrase_for, when

_ACTIVITY = {
    "walk": r"산책|산보|걷기",
    "vet": r"병원|진료|수의사",
    "grooming": r"미용|털\s*정리",
    "other": r"목욕|운동|훈련|교육|여행|외출|놀이|수영|양치|식사|배변",
}
_NOTES = {
    "symptom": r"기침|구토|토했|설사|재채기|콧물|발열|열이|혈변|통증|아파|절뚝|긁|식욕|무기력|가려|핥",
    "medication": r"투약|복약|복용|(?:약|약물|알약|시럽)(?:을|도)?\s*(?:먹|줬|주|발랐|투여)",
    "other": r"컨디션|수면|수분|식욕|활력|식사량|음수량|배변|배뇨|기분|건강\s*메모",
}
_DONE = re.compile(r"하고\s*나서|했|다녀\s*왔|갔|받았|왔다|왔어|왔음|마쳤|끝냈|완료|(?:함|끝|다녀옴|받음)(?:$|\s|[.!])")
_UNITS = r"kg|킬로그램|킬로|키로|그램|g"
_UNCLEAR = "기록할 내용이나 날짜를 조금 더 자세히 알려 주세요."
_HANDOFF = {
    "album": "앨범 만들기는 이 대화에서 아직 지원하지 않아요.",
    "medical_document": "진료 문서는 이 대화에서 판독하거나 저장하지 않았어요.",
    "photo_search": "사진 찾기는 이 대화에서 아직 지원하지 않아요.",
    "photo_post": "피드에 등록할 사진을 첨부해 주세요.",
    "schedule": "앞으로의 일정은 아직 저장할 수 없어요.",
    "out_of_scope": "반려동물 기록과 일반 정보를 도와드려요. 개별 진단과 처방은 수의사와 상담해 주세요.",
    "no_record": "완료된 내 반려동물의 기록을 찾지 못했어요. 이전 기록은 그대로예요.",
    "unknown": _UNCLEAR,
}


@dataclass(repr=False)
class Analysis:
    """공유 포트에 없는 태그·위험 대상과 확인 안내는 저장 정보에 섞지 않는다."""

    intents: list[str]
    record: RecordExtraction = field(default_factory=RecordExtraction)
    tags: list[str] = field(default_factory=list)
    subjects: tuple[str, ...] = ()
    questions: list[str] = field(default_factory=list)
    warning: bool = False
    engine: str = "local"

    def notices_for_upload(self) -> list[str]:
        """사진 검토가 이미 시작된 경우 첨부 요청과 일반 재질문만 생략한다."""
        redundant = {_HANDOFF[k] for k in ("photo_post", "unknown") if k in self.intents}
        return [notice for notice in self.questions if notice not in redundant]

    def collect(self) -> None:
        for intent in self.intents:
            if intent in _HANDOFF:
                self.questions.append(_HANDOFF[intent])
        self.questions = list(dict.fromkeys(self.questions))
        self.warning = any(item.ate for item in self.record.questions)


def _activity(item: Activity, text: str, today: date) -> ExtractedActivity:
    facts = completed_activities(text, "반려동물", today)
    title = literal(item.title, item.evidence, 60)
    for fact in facts:
        if fact.restated and fact.kind == item.activity_type and fact.phrase == item.evidence.strip(" .,!?。"):
            literal(item.evidence, text)
            if not re.fullmatch(_ACTIVITY[item.activity_type] + (r"|동물병원" if fact.kind == "vet" else ""), title):
                raise Unclear
            return ExtractedActivity(activity_type=item.activity_type, title=title, occurred_on=fact.day)
    phrase = phrase_for(item.evidence, text)
    if not re.search(_ACTIVITY[item.activity_type], item.evidence):
        raise AiUnavailableError("activity_mismatch")
    if not any(fact.kind == item.activity_type and fact.phrase in phrase for fact in facts):
        raise Unclear
    # 조사가 끝난 긍정 활동의 정정 도입어만 떼어 날짜를 검사한다.
    # 절 안의 부정·추측, 질문과 다른 작업의 근거 검사는 그대로 둔다.
    correction = re.match(r"^(?:아니(?:야|요)?|아냐)(?:\s+|(?=" + _ACTIVITY[item.activity_type] + r"))", phrase)
    day, at = when(phrase[correction.end():] if correction else phrase, today)
    marker = re.search(_ACTIVITY[item.activity_type], phrase)
    if not marker or not _DONE.search(phrase[marker.end():marker.end() + 36]):
        raise Unclear
    period: TimeOfDay | None = None
    if re.search(r"오전|아침", phrase):
        period = "morning"
    elif re.search(r"저녁|밤", phrase):
        period = "evening"
    elif "오후" in phrase:
        period = "afternoon"
    # 상세 설명이 없으면 팀 서버가 해당 활동에 맞는 후속 질문을 한다.
    detail = item.evidence if re.search(r"[가-힣]{2,}에서|\d+\s*(?:분|시간|km)|예방접종|검사|진찰|커트", phrase) else None
    return ExtractedActivity(
        activity_type=item.activity_type, title=title, description=detail,
        occurred_on=day, occurred_time=at, time_of_day=period,
    )


def _note(item: Note, text: str, today: date) -> ExtractedHealthNote:
    phrase = phrase_for(item.evidence, text)
    day, _ = when(phrase, today)
    if not re.search(_NOTES[item.note_type], item.evidence):
        raise AiUnavailableError("note_mismatch")
    if item.note_type == "medication" and not re.search(
        r"먹었|먹였|줬|발랐|했|함|먹음|투약\s*완료|복용\s*완료", phrase
    ):
        raise Unclear
    return ExtractedHealthNote(note_type=item.note_type, content=item.evidence, noted_on=day)


def _weight(item: Weight, text: str, today: date) -> ExtractedWeight:
    phrase = phrase_for(item.evidence, text)
    day, _ = when(phrase, today)
    if not re.fullmatch(r"\d{1,6}(?:\.\d{1,5})?", item.value):
        raise AiUnavailableError("weight_format")
    value = Decimal(item.value)
    literal(item.value, item.evidence)
    match = re.search(
        rf"(?<![\d.,\-]){re.escape(item.value)}(?!\d|\.\d)\s*({_UNITS})?", phrase, re.I,
    )
    if not match:
        raise AiUnavailableError("ungrounded_weight")
    if (
        re.search(r"사료|간식|약물|용량|목표|증가|감소|쪘|빠졌|섭취|먹였|먹었|복용|투약", phrase)
        or len(re.findall(rf"\d+(?:\.\d+)?\s*(?:{_UNITS})", text, re.I)) > 1
        or re.search(r"\d(?:\.\d+)?\s*(?:또는|아니면|에서|~|이나|나|혹은)\s*\d", phrase)
    ):
        raise Unclear
    unit = (match[1] or "").lower()
    if not unit and (
        not re.search(r"몸무게|체중|반려동물", phrase)
        or re.match(r"분|장|마리|살|개월|시|일|년|번|회|개|ml|mg|시간", phrase[match.end():], re.I)
    ):
        raise Unclear
    normalized = ("g" if unit in {"g", "그램"} else "kg") if unit else None
    if not 0 < value <= (150 if normalized == "kg" else 150000):
        raise Unclear
    return ExtractedWeight(value=value, unit=normalized, measured_on=day)


def project(result: Analysis, data: EvidenceSet, text: str, today: date) -> None:
    found: set[str] = set()
    seen: set[tuple] = set()
    for activity in data.activities:
        try:
            item = _activity(activity, text, today)
        except Unclear:
            continue
        key = (item.activity_type, item.occurred_on, item.occurred_time, item.time_of_day)
        if key not in seen:
            result.record.activities.append(item)
            seen.add(key)
            found.add("activity")
    for note in data.health_notes:
        try:
            value = _note(note, text, today)
        except Unclear:
            continue
        if value not in result.record.health_notes:
            result.record.health_notes.append(value)
            found.add("health_note")
    if data.weight:
        try:
            result.record.weight = _weight(data.weight, text, today)
            found.add("weight")
            if not result.record.weight.unit:
                result.questions.append("몸무게 단위가 kg인가요, g인가요?")
        except Unclear:
            pass
    if data.needs_review or set(result.intents) & {"activity", "health_note", "weight"} - found:
        result.questions.append(_UNCLEAR)
    tags = [tag.strip().lstrip("#").strip() for tag in data.tags]
    grounded = [literal(tag, text, 20) for tag in tags if "반려동물" not in tag]
    result.tags = list(dict.fromkeys(grounded))


def companion_facts(result: Analysis, text: str, today: date) -> None:
    """긴급 턴에서 다른 절의 명시적인 사실만 모델 없이 대조한다. 한 필드의 오류가 경고를 막지 않는다."""
    weights: list[ExtractedWeight] = []
    for phrase in dict.fromkeys(clauses(text)):
        if examine(phrase, "").findings or len(phrase) > 180:
            continue
        # 섭취량과 혼동하지 않도록 몸무게를 명시한 절만 사용한다.
        match = re.search(
            rf"(?:체중|몸무게)(?:은|는|이|가|도)?\s*[:=]?\s*(\d{{1,6}}(?:\.\d{{1,5}})?)"
            rf"(?:\s*(?:{_UNITS}))?(?:이야|야|이에요|예요|입니다|였어|이었어|나왔어)?\s*$",
            phrase, re.I,
        )
        if match:
            try:
                value = _weight(Weight(evidence=phrase, value=match[1]), phrase, today)
                if value not in weights:
                    weights.append(value)
            except (Unclear, AiUnavailableError):
                result.questions.append(_UNCLEAR)
        if not _DONE.search(phrase) and not re.search(r"먹였|줬|발랐|먹었", phrase):
            continue
        for kind, pattern in _ACTIVITY.items():
            marker = re.search(pattern, phrase)
            if not marker:
                continue
            try:
                activity = _activity(
                    Activity(activity_type=kind, evidence=phrase, title=marker[0]), phrase, today
                )
                if activity not in result.record.activities:
                    result.record.activities.append(activity)
            except (Unclear, AiUnavailableError):
                result.questions.append(_UNCLEAR)
        for kind, pattern in _NOTES.items():
            if kind == "other" or not re.search(pattern, phrase):
                continue
            try:
                note = _note(Note(note_type=kind, evidence=phrase), phrase, today)
                if note not in result.record.health_notes:
                    result.record.health_notes.append(note)
            except (Unclear, AiUnavailableError):
                result.questions.append(_UNCLEAR)
    if len(weights) == 1:
        result.record.weight = weights[0]
        result.intents.append("weight")
        if not weights[0].unit:
            result.questions.append("몸무게 단위가 kg인가요, g인가요?")
    elif weights:
        result.questions.append("어느 몸무게를 기록할까요?")
    if result.record.activities:
        result.intents.append("activity")
    if result.record.health_notes:
        result.intents.append("health_note")
    result.collect()
