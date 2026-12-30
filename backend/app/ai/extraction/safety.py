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
# 음식 이름 사이의 나열 구분자만 묶는다. 동사·부정·새 주체가 끼면 절 경계를 유지한다.
_FOOD_LIST = re.compile(
    rf"((?:{_FOOD.pattern})(?:[ \t]*(?:한|두|세|네|\d+)[ \t]*(?:알|개|쪽|조각|그램|g))?)"
    r"[ \t]*(?:[,、][ \t]*(?:그리고|및|또)?|그리고|및|또)[ \t]*"
    rf"(?=(?:{_FOOD.pattern})(?!만|뿐|(?:이|가|은|는)?(?:말고|빼고|제외|아니)))"
)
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
    retracted_only: bool = False


# 같은 사건의 두 가능성을 나란히 제시한 말은 확정 부정과 다르다.
_OPTION = re.compile(
    r"(?:안|못)?(?:먹었|삼켰|핥았|섭취했)(?:는지|나)|"
    r"(?:안|못)?(?:먹은|삼킨|핥은|섭취한)(?:건지|것인지|건가)|"
    r"(?:먹|삼키|핥|섭취하)지(?:는|도)?(?:않았|못했)(?:는지|나)|"
    r"(?:먹|삼키|핥|섭취하)지(?:는|도)?(?:않은|못한)(?:건지|것인지|건가)|아닌지"
)
_BELIEF = re.compile(
    r"(?:줄(?:로)?알았|(?:다고|라고)(?:생각했|착각했)|(?:것|거)같았)"
    r"(?:는데|으나|지만|어|어요|네|습니다|다)$"
)
_EXAMPLE = re.compile(r"예문|예시|인용|실습|기사|가상의|상상|문장|예로들|라고(?:말|적|쓰)|다고가정")
_CONFIRM = re.compile(
    r"^(?:알고보니(?:까)?|(?:다시|더|직접|나중에|자세히|막상|지금)?"
    r"(?:확인(?:해)?(?:보니(?:까)?|봤더니|하니|했더니|결과)|보니(?:까)?|봤더니|살펴보니|알아보니)|"
    r"실제로는|실은|사실(?:은)?|정정(?:할게)?|아니|이미|몰래|결국|방금|정말|진짜|조금|전혀|다)"
)
_PREDICATE = re.compile(
    r"(?:안|못)?(?:먹었|삼켰|섭취했|핥았|먹은|삼킨|섭취한|핥은)|"
    r"(?:먹|삼키|섭취하|핥)지(?:는|도)?(?:않았|못했|않은|못한)"
)
_ENDING = re.compile(
    r"(?:어|어요|습니다|다|네|네요|더라|더라고요?|(?:게|것이|건)(?:아니야|아니었어|아니에요)|"
    r"나봐요?|는지모르겠어|을지도(?:몰라|모르겠어)|(?:것|거)같아요?|을수도있어요?)[?？]?"
)


_OWN = re.compile(r"(?:우리|저희)(?:집)?(?:강아지|고양이|반려견|반려묘|반려동물|아이|애)(?:가|이|는|은)")


def _only_belief(part: str, name: str) -> bool:
    """독립된 정정 문장 하나일 때만 모델을 생략한다. 동반 내용은 원래 분류로 보낸다."""
    if name:
        part = re.sub("^" + re.escape(name) + r"[이가은는]", "", part)
    part = _OWN.sub("", part, count=1)
    start = _FOOD.match(part)
    if not start:
        return False
    action = re.sub(r"^(?:은|는|을|를|도)", "", part[start.end():])
    verb = _PREDICATE.match(action)
    return bool(verb and _BELIEF.fullmatch(action[verb.end():]))


def _alternatives(part: str) -> bool:
    options = _OPTION.findall(part)
    if len(options) != 2:
        return False
    negative = [token == "아닌지" or bool(_NEGATED.search(token)) for token in options]
    return negative[0] != negative[1]


def _food_names(part: str, name: str) -> list[str]:
    result = []
    for token in _FOOD.finditer(part):
        tail = part[token.end():]
        if token[0] == name and not tail.startswith(("을", "를")):
            continue
        if not _EXCLUDE.match(tail):
            result.append("초콜릿" if token[0] == "초콜렛" else token[0])
    return list(dict.fromkeys(result))


def _resolve(next_part: str, foods: list[str], name: str) -> tuple[list[str], Level | None] | None:
    """인접한 절에서만 앞의 추측을 해소한다. 다른 사람·먹거리·새 시점은 이어 붙이지 않는다."""
    if actor_of(next_part, name, "pet") != "pet":
        return None
    text = re.sub(r"\s+", "", next_part)
    named = _food_names(text, name)
    if named and not set(named).issubset(foods):
        return None
    # 명시하지 않은 대상은 앞에서 언급한 음식이 하나인 경우에만 이어 받는다.
    if not named and len(foods) != 1:
        return None
    while text:
        match = _CONFIRM.match(text) or _OWN.match(text)
        if match:
            text = text[match.end():]
        elif name and text.startswith(name) and text[len(name):].startswith(("가", "이", "는", "은")):
            text = text[len(name) + 1:]
        elif match := _FOOD.match(text):
            text = re.sub(r"^(?:은|는|을|를|도|이|가|와|과)", "", text[match.end():])
        else:
            break
    verb = _PREDICATE.match(text)
    if not verb or not _ENDING.fullmatch(text[verb.end():]):
        return None
    if _UNCERTAIN.search(text):
        return named or foods, "suspected"
    return named or foods, None if _NEGATED.search(text) else "actual"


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
    pieces: list[str] = []
    for section in re.split(r"(?<=알았으나)|(?<=생각했으나)|(?<=같았으나)", text):
        # 공백 제거 후에도 '마카다미아, 마늘'의 경계가 '아마'라는 추측 표현이 되지 않게 한다.
        for part in fragments(_FOOD_LIST.sub(r"\1·", section)):
            # ‘마늘을 먹었는지 양파를 안 먹었는지’는 한 사건의 찬반이 아니다.
            trimmed = re.sub(r"\s+", "", part)
            options = list(_OPTION.finditer(trimmed))
            if (len(options) == 2 and _FOOD.search(trimmed[options[0].end():])
                    and len(_food_names(trimmed, name)) > 1):
                pieces.extend((trimmed[:options[0].end()], trimmed[options[0].end():]))
            else:
                pieces.append(part)
    consumed = -1
    retracted_only = False
    for index, phrase in enumerate(pieces):
        if index == consumed:
            continue
        who = actor_of(phrase, name, who)
        compact = re.sub(r"\s+", "", phrase)
        correcting = correcting or bool(re.match(r"^(?:정정|아니[야요]?|아냐|잘못|착각|사실은)", compact))
        foods = _food_names(compact, name)
        if foods or any(token[0] != name for token in _FOOD.finditer(compact)):
            mentioned = True
        if who in {"person", "other"}:
            if correcting and _ATE.search(compact):
                for item in foods or last:
                    findings.pop(item, None)
                correcting = False
            continue
        if not foods:
            if _NEGATED.search(compact):
                if correcting or re.search(r"정정|아니|아냐|잘못|착각|사실", phrase):
                    for item in last:
                        findings.pop(item, None)
                    correcting = False
            else:
                companion.append(phrase)
            continue
        if _EXAMPLE.search(compact):
            continue

        choice = _alternatives(compact) and len(foods) == 1
        denial = bool(_NEGATED.search(compact)) and not choice
        tentative = bool(_BELIEF.search(compact)) or choice or bool(_UNCERTAIN.search(compact))
        resolved = None
        if (who == "pet" and index + 1 < len(pieces)
                and (_BELIEF.search(compact) or choice or (not denial and _ATE.search(compact) and tentative))):
            resolved = _resolve(pieces[index + 1], foods, name)
        if denial and not resolved:
            if correcting or re.search(r"정정|아니|아냐|잘못|착각|사실", phrase):
                for item in foods:
                    findings.pop(item, None)
                correcting = False
            continue
        if not (_ATE.search(compact) or choice or resolved):
            continue

        # 모든 음식에 같은 부정을 씌우지 않는다. 미확정 대상은 메모로 바꾸지 않는다.
        decisions: dict[str, Level] = {}
        if not denial:
            level: Level = "suspected" if who == "unclear" or tentative else "actual"
            decisions.update(dict.fromkeys(foods, level))
        if resolved:
            consumed = index + 1
            selected, decision = resolved
            for item in selected:
                if decision:
                    decisions[item] = decision
                else:
                    decisions.pop(item, None)
            retracted_only = len(pieces) == 2 and not decisions and _only_belief(compact, name)
        for subject, level in decisions.items():
            previous = findings.get(subject)
            if not previous or previous.level == "suspected" or re.search(r"정정|아니|잘못", phrase):
                findings[subject] = Finding(subject, level, phrase)
        last = list(decisions)
        correcting = False
    return Exam(tuple(findings.values()), mentioned, ". ".join(companion), retracted_only)
