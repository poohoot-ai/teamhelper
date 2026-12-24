"""원문 절 전체를 확인한다. '안'을 뺀 짧은 인용으로 판정을 바꾸지 못하게 한다."""

import re
from dataclasses import dataclass
from datetime import date, time, timedelta
from unicodedata import normalize
from typing import Literal

from app.ai.errors import AiUnavailableError

from .facts import fragments, subject as actor_of

_BREAKS = re.compile(
    r"[,，;\n!。]|(?<!\d)\.|\.(?!\d)|(?<=[?？])"
    r"|\s+(?:그리고|하지만|그런데|근데)\s+|(?<=[했었았켰갔왔]고)\s+|(?<=지만)\s+|(?<=는데)\s+"
)
_NOT_FACT = re.compile(
    r"아니|아냐|않|(?:안|못)\s*(?:했|하|해|갔|가|다녀|먹|받|간|본|줬|걸|함|감|옴)|"
    r"취소|없[어었음다]|하지\s*마|안\s*한|못\s*한|안\s*된다|"
    r"할까|해도|의심|것\s*같|인\s*듯|[?？]|맞아|맞나요|알려|괜찮|언제|얼마|가능해|[하했]나요|인가요|"
    r"뭐야|무엇|무슨|방법|이유|정보|진단해|약\s*추천|처방해|투약량|먹여도|먹이면|먹어도|"
    r"했어야|했으면|했다면|할\s*수|갈\s*수|예를\s*들|가정|(?:했|갔|먹었)을까|"
    r"내일|모레|다음\s*(?:주|달|번|날)|예정|예약|계획|예상|나중에|투약일|"
    r"(?:할|갈|먹을|받을)\s*(?:거|것|게|예|래|생각)|(?:가|하|받|먹)려고|해야|하기로|가기로|하겠|갈게"
)
_RELATIVE = {"그제": -2, "그저께": -2, "어제": -1, "오늘": 0, "내일": 1, "모레": 2}
_DATE = re.compile(r"(\d{4})(?:년\s*|[-./])(\d{1,2})(?:월\s*|[-./])(\d{1,2})일?")
_CLOCK = re.compile(
    r"(?<!\d)(오전|아침|오후|저녁|밤)?\s*(\d{1,2})\s*(?::(\d{2})|시(?!간)(?:\s*(\d{1,2})분|\s*(반))?)"
)

def clauses(text: str) -> list[str]:
    return [s.strip() for s in _BREAKS.split(text) if s.strip()]


def literal(value: str, text: str, limit: int = 180) -> str:
    if not value.strip() or len(value) > limit or value not in text:
        raise AiUnavailableError("ungrounded")
    return value


def phrase_for(evidence: str, text: str) -> str:
    quote = literal(evidence, text).strip(" \t\n,.!;。")
    matches = [part for part in clauses(text) if quote and quote in part]
    if len(matches) != 1:
        raise AiUnavailableError("ambiguous_evidence")
    return matches[0]


class Unclear(ValueError):
    """인용은 있지만 해당 항목을 확정하기 어렵다. 나머지 항목은 별도로 처리한다."""


def when(phrase: str, today: date, *, past: bool = True) -> tuple[date | None, time | None]:
    if past and _NOT_FACT.search(phrase):
        raise Unclear
    dates = {today + timedelta(days=n) for word, n in _RELATIVE.items() if word in phrase}
    try:
        dates.update(date(int(y), int(m), int(d)) for y, m, d in _DATE.findall(phrase))
    except ValueError:
        raise Unclear from None
    # 불명확한 날짜 단서를 게시일로 자동 변환하지 않는다.
    if len(dates) > 1 or re.search(
        r"(?:지난|다음|이번)\s*(?:주|달)|[월화수목금토일]요일|\d+\s*(?:일(?:\s*전)?|월|년)|\d{1,2}/\d{1,2}",
        _DATE.sub("", phrase),
    ):
        raise Unclear
    day = next(iter(dates), None)
    if past and day and day > today:
        raise Unclear
    times = _CLOCK.findall(phrase)
    if len(times) != 1:
        return day, None
    period, value, minute, mins, half = times[0]
    hour = int(value)
    if period:
        if not 1 <= hour <= 12:
            raise Unclear
        hour = hour % 12 + (12 if period in {"오후", "저녁", "밤"} else 0)
    elif not minute and 1 <= hour <= 12:
        return day, None
    try:
        return day, time(hour, int(minute or mins or (30 if half else 0)))
    except ValueError:
        raise Unclear from None


_FOODS = ("초콜릿", "초콜렛", "건포도", "청포도", "포도", "양파", "마늘", "자일리톨", "마카다미아", "카페인")
_FOOD = re.compile("|".join(_FOODS))
_ATE = re.compile(
    r"먹(?:는(?:것|걸|중)|었|은|어버|는중|는것같|고있|고$|음|인)|먹였|"
    r"삼(?:켰|킨|킴|키는중|키는것같|키고있|키고$)|섭취(?:했|한|함|중|해|하였|\s*의심)|핥(?:았|은|아\s*먹)"
)
_NEGATED = re.compile(
    r"(?:안|못)(?:먹|삼|핥|섭취)|(?:먹|삼키|핥|섭취하|먹고있|삼키고있)지(?:는|도)?(?:않|못)|"
    r"(?:먹은|먹었던|삼킨|핥은|섭취한|먹었다는|삼켰다는)(?:게|건|것은|것이|거|줄|적이)?(?:아니|아냐|없)|"
    r"(?:먹었|삼켰|핥았|섭취했)(?:던)?\s*(?:다면|으면|을\s*(?:경우|때))|"
    r"가정(?:해|하|할|인데)|먹는다면|먹는경우|삼킨다면|먹는다며|예(?:를\s*들|시)|만약|먹어도|먹이면|먹여도|먹으면|"
    r"먹었어야|섭취해도|먹을\s*(?:예정|계획)"
)
_UNCERTAIN = re.compile(
    r"같|의심|아마|몰라|모르|지도|을까|가능성|수도|있나|들은|들었|대요|듯|인지|는지|나\s*봐|나\s*보|"
    r"(?:먹었|삼켰|핥았|섭취했)나|사진\s*(?:속|보고|에는)|추정|기억이\s*안|[?？]"
)
_EXCLUDE = re.compile(r"(?:이|가|은|는)?\s*(?:말고|아니고|아니라|빼고|제외)")
Level = Literal["actual", "suspected"]


@dataclass(frozen=True, repr=False)
class Finding:
    subject: str
    level: Level
    phrase: str


@dataclass(frozen=True, repr=False)
class Exam:
    findings: tuple[Finding, ...]
    mentions_food: bool
    companion: str


def examine(text: str, name: str) -> Exam:
    text, name = re.sub(r"[\u200b-\u200d\ufeff]", "", normalize("NFKC", text)), normalize("NFKC", name)
    findings: dict[str, Finding] = {}
    # 직접 인용과 자전적 경험을 분리한다. 문자 그대로 전해 들은 예시는 경고 근거가 아니다.
    text = re.sub(r"""“[^”]*”|‘[^’]*’|"[^"]*"|'[^']*'|「[^」]*」|『[^』]*』""", " ", text)
    mentioned = False
    who = "pet"
    companion: list[str] = []
    last: list[str] = []
    correcting = False
    # 과거의 부정적 추측이 명시적으로 뒤집히는 문장만 바로 다음 절에
    # 잠시 연결한다. 독립 문장, 주체·음식 전환에는 대상이 이어지지 않는다.
    pieces = [part for section in re.split(r"(?<=알았으나)", text) for part in fragments(section)]
    uncertain_subjects: list[str] = []
    for part in pieces:
        phrase = part.strip()
        if not phrase:
            continue
        prior = who
        who = actor_of(phrase, name, who)
        previous, uncertain_subjects = uncertain_subjects, []
        foods = []
        compact = re.sub(r"\s+", "", phrase)
        correcting = correcting or bool(re.match(r"^(?:정정|아니[야요]?|아냐|잘못|착각|사실은)", compact))
        for food in _FOOD.finditer(compact):
            word = food[0]
            suffix = compact[food.end():]
            if word == name and not suffix.startswith(("을", "를")):
                continue
            mentioned = True
            if not _EXCLUDE.match(suffix):
                foods.append("초콜릿" if word == "초콜렛" else word)
        if who in {"person", "other"}:
            if correcting and _ATE.search(compact):
                for item in foods or last:
                    findings.pop(item, None)
                correcting = False
            continue
        if _NEGATED.search(compact):
            if (who == "pet" and foods and re.search(
                r"(?:안먹은|못먹은|먹지않은|삼키지않은|섭취하지않은)줄(?:로)?알았(?:는데|으나|지만)$",
                compact
            )):
                uncertain_subjects = foods
            if correcting or re.search(r"정정|아니|아냐|잘못|착각|사실", phrase):
                for subject in foods or last:
                    findings.pop(subject, None)
                correcting = False
            continue
        if (not foods and previous and prior == who == "pet"
                and re.fullmatch(
                    r"(?:알고보니|확인해보니|실은|사실은|이미|몰래|결국|방금|정말|진짜|조금|다)*"
                    r"(?:먹었|삼켰|섭취했|먹은|삼킨|섭취한)"
                    r"(?:어|어요|습니다|다|네|네요|더라|나봐|나봐요|을지도몰라|을지도모르겠어|것같아|것같아요|을수도있어|을수도있어요)[?？]?",
                    compact
                )):
            foods = previous
        if not foods:
            companion.append(phrase)
            continue
        if re.search(r"예문|예시|인용|실습|기사|가상의|상상|문장|예로들|라고(?:말|적|쓰)|다고가정", compact):
            continue
        if not _ATE.search(compact):
            continue
        level: Level = "suspected" if who == "unclear" or _UNCERTAIN.search(compact) else "actual"
        for subject in foods:
            previous = findings.get(subject)
            if not previous or previous.level == "suspected" or re.search(r"정정|아니|잘못", phrase):
                findings[subject] = Finding(subject, level, phrase)
        last = foods
        correcting = False
    return Exam(tuple(findings.values()), mentioned, ". ".join(companion))
