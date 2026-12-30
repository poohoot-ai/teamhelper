"""#48 · 한 발화에서 분류를 공유하고 필요한 사실만 추출한다.

기록 후보와 음식별 안내 대상을 분리한다.
DB·저장·경고 카드와 분리해 동일한 판정기를 사용한다.
"""

import re

import httpx

from app.ai.intent import Planner, knowledge_span, protected_input
from app.ai.intent.responses import Responses
from app.ai.schemas import ExtractedHealthNote, KnowledgeQuestion, RecordContext, RecordExtraction

from .evidence import extract_evidence
from .facts import compact, duration_reply, ground, withdrawn_only
from .project import Analysis, companion_facts, project
from .safety import Exam, examine

_TOPICS = {
    "food": re.compile(
        r"초콜릿|초콜렛|건포도|청포도|포도|양파|마늘|자일리톨|마카다미아|카페인|커피|부추|코코아|"
        r"아보카도씨|옥수수속대|뼈"
    ),
    "disease": re.compile(r"관절염|당뇨|슬개골탈구|만성신장질환"),
}

_ASKING = re.compile(r"[?？]|궁금|알려|뭐|어떤|먹어도|먹여도|괜찮|위험|정보|나요|될까|해도돼|증상은")


def questions(text: str, intents: list[str]) -> list[KnowledgeQuestion]:
    """원문 순서대로 정해진 검색어만 반환한다. 질병 주제의 모호성은 그대로 보류한다."""
    phrase = compact(knowledge_span(text) or "")
    if not _ASKING.search(phrase):
        return []
    matches = sorted(
        (match.start(), category, match[0].replace("초콜렛", "초콜릿"))
        for category, subjects in _TOPICS.items() if category in intents
        for match in subjects.finditer(phrase)
    )
    topics = dict.fromkeys((category, word) for _, category, word in matches)
    if len(topics) > 1 and any(category != "food" for category, _ in topics):
        return []
    return [KnowledgeQuestion(category=kind, subject=word) for kind, word in topics]


def emergency(exam: Exam, text: str, context: RecordContext) -> Analysis:
    """개별 섭취는 각각 구분한다. 의심 표현 자체를 건강 기록으로 확정하지 않는다."""
    result = Analysis(["food"], subjects=tuple(item.subject for item in exam.findings))
    result.record.questions = [
        KnowledgeQuestion(category="food", subject=subject, ate=True)
        for subject in result.subjects
    ]
    actual = {item.subject for item in exam.findings if item.level == "actual"}
    result.record.health_notes = [
        ExtractedHealthNote(note_type="other", content=f"{subject} 섭취")
        for subject in result.subjects if subject in actual
    ]
    companion_facts(result, exam.companion, context.today)
    ground(result.record, text, context.pet_name, context.today, actual_foods=actual,
           warning_foods=set(result.subjects))
    return result


# 주어·시점·행동·부정 종결어미 하나만 허용한다. 접속절, 질문, 인용, 반전,
# 미확정, 투약·수치, 음식 이름은 이 단축 경로에서 판단하지 않는다.
_NEGATIVE_REPORT = re.compile(
    r"(?:오늘|어제|그제|그저께)?(?:은|는)?"
    r"(?:(?:우리|저희)?(?:강아지|고양이|반려견|반려묘|반려동물)(?:이|가|은|는)?)?"
    r"(?:(?:(?:동물)?병원|산책|미용|진료)(?:에|엔|을|를|은|는|에는|도|에도)?"
    r"(?:가|하|방문하|다녀오|받)지(?:는|도)?않았"
    r"|(?:기침|구토|재채기|설사|콧물|통증|발열)(?:이|가|은|는|도)?(?:전혀)?없었)"
    r"(?:어|어요|다|습니다|음)[.!。]?"
)


def local_answer(text: str, context: RecordContext) -> Analysis | None:
    """보호자가 실제로 제출한 메시지 안에서만 실행한다."""
    exam = examine(text, context.pet_name)
    if exam.findings:
        return emergency(exam, text, context)
    if context.open_question and duration_reply(compact(text).rstrip(".!")):
        return Analysis(["follow_up"], record=RecordExtraction(answers_open_question=True))
    if not context.open_question and (exam.retracted_only or _NEGATIVE_REPORT.fullmatch(compact(text))):
        report = Analysis(["no_record"])
        report.collect()
        return report
    if withdrawn_only(text, context.pet_name, context.today):
        return Analysis(["no_record"], questions=["정정된 내용은 저장하지 않았어요. 이전 기록은 그대로예요."])
    return None


class GPTRecordExtractor:
    def __init__(
        self, api_key: str, *, transport: httpx.BaseTransport | None = None,
        intent_model: str = "gpt-6-luna", record_model: str = "gpt-5.4-mini",
    ) -> None:
        self._planner = Planner(api_key, transport=transport, model=intent_model)
        self._api = Responses(api_key, transport, record_model=record_model)

    def extract(self, text: str, context: RecordContext) -> RecordExtraction:
        return self.analyze(text, context).record

    def analyze(self, text: str, context: RecordContext) -> Analysis:
        if local := local_answer(text, context):
            return local
        data = protected_input(text, context)
        plan = self._planner.from_input(data, context)
        result = Analysis(list(plan.intents), engine="sequential")
        safe = data["text"]
        if plan.tool == "extract_record":
            project(result, extract_evidence(self._api, data, plan), safe, context.today)
            if ground(result.record, safe, "반려동물", context.today, actual_foods=set()):
                result.questions.append("누구의 일인지, 실제로 한 일인지 확인해 주세요.")
        if {"food", "disease"}.intersection(plan.intents):
            result.record.questions = questions(safe, plan.intents)
            if not result.record.questions:
                result.questions.append("일반적인 음식이나 질병 정보를 보려면 주제를 하나만 알려 주세요.")
        if "follow_up" in plan.intents:
            result.questions.append("어떤 활동에 관한 답인지 조금 더 알려 주세요.")
        result.collect()
        return result
