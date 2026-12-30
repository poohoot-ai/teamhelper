"""한 발화 안에서 기록 후보에 대응하는 주체·시점·완료 근거만 허용한다.

모델 인용과 원문은 호출 중에만 대조한다. 사람/다른 동물의 경험이나 권유를
현재 동물의 활동으로 바꾸지 않는다. 이전 메시지의 확정 행은 수정하지 않는다.
"""

import re
from collections.abc import Iterator
from decimal import Decimal
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal
from unicodedata import normalize

from app.ai.schemas import RecordExtraction

Subject = Literal["pet", "other", "person", "unclear"]
_ANIMAL = r"(?:고양이|강아지|개|반려견|반려묘|반려동물|냥이|멍이|댕댕이|아이|애|아가|펫)"
_SUBJECT = re.compile(
    rf"(?P<other>(?:다른|남의|남이키우는|타인의|누군가의|옆집|이웃집?|친구네?|동네|길|낯선|지인네?|그집|옆에있던|지나가던|버려진|유기|타)(?:의|집|집의|집에사는)?{_ANIMAL}"
    r"|길냥이|길고양이|유기견|유기묘|다른애|다른아이|걔네집|다른집애)"
    rf"|(?P<own>(?:우리집?|저희집?|내|제){_ANIMAL}|내새끼|반려동물|반려묘|반려견)"
    rf"|(?P<it>(?:그|저){_ANIMAL}|걔|그녀석|그친구|그쪽애)"
    r"|(?P<human>내가|제가|(?:나|저|사람|엄마|아빠|보호자|형|누나|언니|아기|동생|남편|아내|친구|이웃|의사|아이)(?:가|이|은|는|도|만))"
    r"|(?P<pet>고양이|강아지|냥이|댕댕이)(?=가|이|은|는|도|와|를|랑|만)"
)
_SPLIT = re.compile(
    r"[,，;\n!。]|(?<!\d)\.|\.(?!\d)|(?<=[?？])|"
    r"\s*(?:그리고|그러나|하지만|그런데|근데|반면에?|반대로)\s*|"
    r"(?<=지만)|(?<=는데)|(?<=같은데)|(?<=갔다가)|(?<=왔다가)|(?<=했다가)|(?<=받았다가)|"
    r"(?<=[했었았켰갔왔않줬]고)|(?<=먹였고)|(?<=먹고)(?!\s*(?:싶|있))|(?<=삼키고)(?!\s*(?:싶|있))|"
    r"(?<=하고나서)|(?<=않고)|(?<=말고)|(?<=아니라)|(?<=아니고)|(?<=같고)|(?<=모르겠고)|"
    r"(?<=[왔갔했]어)\s+(?=아니(?:요|야)?\s)|(?<=[왔갔했]어)\s+(?![가-힣]*\s*아니)|(?<=다녀왔지)\s+"
)
_CORRECTION = re.compile(r"정정|취소|착각|잘못(?:썼|말|적|기록|봤)|사실은|아까.+(?:아니|빼)|^(?:아니[야요]?|아냐)$")
# "알고 보니 병은 아니었어"는 진단을 부정한다. 행위 자체를 바로잡는 독립절만 취소한다.
_RETRACT_PREVIOUS = re.compile(
    r"^(?:알고보니(?:까)?|다시(?:보니|확인해보니)|생각해보니)"
    r"(?:아니(?:었|야|네|더)|안(?:갔|했|다녀왔|받았)|못(?:갔|했|다녀왔|받았))"
)
_NEGATIVE = re.compile(
    r"(?:안|못)(?:가|갔|감|간|했|하|해|먹|받|줬|다녀|걸|방문|데려|끝|나갔|옴)|"
    r"않|아니|아냐|없|거짓|착각|잘못|취소|말고|빼고|제외|못했|못간|안한|무산|불발|미방문|미실시|실패|보류|미뤘|연기|거부"
)
_NONFACT = re.compile(
    r"[?？“”‘’「」『』\"']|예시|가정|만약|예를들|가상|상상|꿈|"
    r"목격|전해|들었|들음|친구말|아마|추측|추정|확실하|모르|의심|기억[이안]|했다고|갔다고|왔다고|라던|"
    r"(?:했|갔|왔|받았|끝났|됐)었(?:다면|으면|을|더라면|다고|겠|는지|나|을까)|"
    r"(?:했|갔|왔|받았|끝났|됐|했었)(?:다는|다니|다더|나|을|대|더라던|었나|다고|다면|으면|어야|으면좋|을텐)|"
    r"(?:거|것|인|을|한|간|온)(?:같|지도|듯)|(?:갔|했|왔|받았|된|간|한|온)(?:는지|지모|지않|더라면|니|지요|을지)|"
    r"바라|권하|권유|권장|추천|해볼|다가오|일까|궁금|어떻|언제|해야|할까|인가요|해도|알려|하지마|하면|가면|될까|"
    r"예약|일정|계획|예정|준비|내일|모레|다음|나중|이따|바람|희망|싶|(?:가|하|받)려|(?:가|하)기로|"
    r"갈거|할거|하러|전까지|할텐|봐야|볼까|하려다|이야기를|라고(?:말|했)|내용|쓰인|사례|연습|문장"
)
_HISTORY = re.compile(r"예전|옛날|과거|한달전|지난(?:주|달|번|해)|작년|며칠전|기록(?:을|이|에|은|만)?(?:찾|조회|삭제|수정|보여|검색|지워|있)")
_ACTIVITY = re.compile(
    r"(?P<walk>산책|산보|걷기)|(?P<vet>(?:동물)?병원|수의사|진료)|(?P<grooming>미용|털정리)|"
    r"(?P<other>목욕|운동|훈련|교육|여행|외출|놀이|수영|양치|식사|배변)"
)
_NOTE = {
    "symptom": re.compile(r"기침|구토|토했|설사|재채기|콧물|발열|열이|혈변|통증|아파|절뚝|긁|식욕|무기력|가려|핥"),
    # 약 수령·처방·필요성·알림 요청에는 투약 기록을 남기지 않는다.
    # 같은 절에서 약과 직접 연결된 완료 진술만 모의·실제 추출 공통으로 인정한다.
    "medication": re.compile(
        r"(?:(?:투약|복약|복용|약(?:을|도)?투여)(?:을|도)?(?:했|함|완료)"
        r"|약(?:을|도|은)?(?:잘|다|방금|직접|벌써|이미){0,3}(?:먹었|먹였|줬|주었|발랐|먹음|먹임|줌))"
        r"(?:어|어요|다|습니다|음|네|네요|지|고|는데)?[.!~…]*$"
    ),
    "other": re.compile(r"컨디션|수면|수분|식욕|활력|식사량|음수량|배변|배뇨|기분|건강메모"),
}
_PRE = r"(?:[은는을를이가에엔로도만랑와과서]|까지|에서|으로|같이|함께|직접|방금|벌써|이미|무사히|잘|오늘|어제|오전|오후|저녁|아침|점심|조금|한번|두번|[0-9]+(?:분|시간|시|번|km)){0,8}"
_PAST = r"(?:다녀왔|갔(?:다왔)?|방문했|데려갔|다녀옴|갔다옴|방문함|도착했|들렀|들렸)"
_COMPLETE = {
    "walk": re.compile(_PRE + r"(?:나갔|갔다왔|다녀왔|갔|하고왔|했|완료|끝냈|다녀옴|갔다옴|함|마쳤|시켰|나왔|끝남|끝$)"),
    "vet": re.compile(_PRE + r"(?:(?:가야|가봐야|가야만)(?:해서|돼서|하니까|해서결국)(?:결국|직접)?)?(?:방문|내원|진찰|접종|검사|치료)?(?:"
                      + _PAST + r"|내원했|받았|받음|완료|보고왔|봤어|진찰받았|마쳤|끝났|방문기록함)"),
    "grooming": re.compile(_PRE + r"(?:받았|맡겼|했|끝냈|시켰|완료|다녀왔|하고왔|했음|함|마쳤|받음)"),
    "other": re.compile(_PRE + r"(?:했|갔|다녀왔|마쳤|시켰|끝냈|완료|함|나갔|받았|하고왔)"),
}
_DATES = {"그제": -2, "그저께": -2, "어제": -1, "오늘": 0}
_DATE = re.compile(r"(?<!\d)(\d{4})(?:년|[-./])(\d{1,2})(?:월|[-./])(\d{1,2})일?")


def compact(text: str) -> str:
    return re.sub(r"[\s\u200b-\u200d\ufeff]", "", normalize("NFKC", text))


def fragments(text: str) -> list[str]:
    return [s.strip() for s in _SPLIT.split(normalize("NFKC", text)) if s.strip()]


def subject(text: str, name: str, previous: Subject = "pet") -> Subject:
    """지시어는 직전 주체를 계승한다. 같은 명사 안의 '다른 고양이'를 덮어쓰지 않는다."""
    value = compact(text)
    pet_name = compact(name)
    who = previous
    markers: list[tuple[int, Subject]] = []
    for match in _SUBJECT.finditer(value):
        kind = match.lastgroup
        if kind == "it":
            if not markers and who == "pet":
                who = "unclear"
            continue
        if kind == "other":
            markers.append((match.end(), "other"))
        elif kind == "human":
            markers.append((match.end(), "person"))
        else:
            markers.append((match.end(), "pet"))
    if pet_name:
        for m in re.finditer(re.escape(pet_name) + r"(?=[가이은는도랑와과를을만])", value):
            if not re.search(r"다른|남의|친구네|이웃|옆집", value[max(0, m.start() - 6):m.start()]):
                markers.append((m.end(), "pet"))
    if markers:
        who = max(markers, key=lambda entry: entry[0])[1]
    # 보호자가 병원에 데려간 경우는 동물의 방문이다. 본인만 간 경우와 구분한다.
    if (who == "person" and re.search(r"데리고|데려갔|데려왔", value)
            and not re.search(r"남의|다른|이웃|친구|타인|사람|옆집", value)):
        who = "pet"
    return who


@dataclass(frozen=True, repr=False)
class Fact:
    kind: str
    phrase: str
    day: date | None
    restated: bool = False


def _date(value: str, today: date) -> date | None:
    days = {today + timedelta(days=offset) for token, offset in _DATES.items() if token in value}
    days.update(date(int(y), int(m), int(d)) for y, m, d in _DATE.findall(value))
    if len(days) > 1 or re.search(r"(?:지난|이번|다음)(?:주|달|해)|[월화수목금토일]요일|\d+(?:일전|월|년)", _DATE.sub("", value)):
        raise ValueError
    return next(iter(days), None)


def _truth(value: str) -> bool:
    return not (_NONFACT.search(value) or _NEGATIVE.search(value) or _HISTORY.search(value))


# 단독 "아니,"를 발견한 순간에는 지울 대상을 알 수 없다. 다음 절에서
# 행동 자체의 정정인지, 진단·검사·다른 동물에 관한 이야기인지 구분한다.
_REPAIR = re.compile(r"^(?:아니야|아니요|아냐|아니)(?!라|고|면|었|겠|[?？])")
_REPHRASE = re.compile(
    r"^(?:(?:다시|정확히|정확하게)(?:말|얘기|설명)|정정|고쳐말)"
    r"(?:할게(?:요)?|하면|하자면|할께(?:요)?|하겠습니다|합니다)$"
)
_DENY_COMPLETION = re.compile(
    _PRE + r"(?:(?:방문|내원|진료|산책|미용)(?:을|은|도|만)?)?"
    r"(?:(?:안|못)(?:갔|했|다녀왔|받았|나갔|데려갔|방문했|시켰)|"
    r"(?:가|하|다녀오|받|나가|데려가|방문하|시키)지(?:는|도)?(?:않|못)|"
    r"(?:갔|했|다녀왔|받았)(?:던|다는|다는게)(?:적이없|건아니|게아니|것은아니|사실이아니)|"
    r"(?:간|한|다녀온|받은)(?:적이없|건아니|게아니|것은아니)|(?:아니라|아니고|취소))"
)


def _withdraw(
    facts: list[Fact], statement: str, today: date, kind: str | None = None,
    noun: str | None = None,
) -> None:
    """같은 발화에서 같은 날·활동에 해당하는 가장 가까운 한 건만 철회한다."""
    if re.search(r"[?？]|내일|모레|다음|예약|가정|만약|(?:갔|했|왔)(?:다면|을까|는지)", statement):
        return
    try:
        day = _date(statement, today)
    except ValueError:
        return
    for i in range(len(facts)-1, -1, -1):
        fact = facts[i]
        if kind is not None and fact.kind != kind:
            continue
        if kind == "other" and noun not in compact(fact.phrase):
            continue
        if day is not None and day != (fact.day or today):
            continue
        del facts[i]
        return


_DENIED = re.compile(
    r"(?P<day>오늘|어제|그제|그저께)?"
    r"(?:(?:우리|저희)(?:집)?(?:고양이|강아지|반려동물)(?:가|이|는|은)?)?"
    r"(?P<label>(?:동물)?병원|산책|산보|미용)(?:을|를|도|은|는|에|엔)?"
    r"(?:안|못)(?:다녀왔|갔|했|받았)(?:어|어요|다|습니다|음|는데|지만)"
)
_ASSERTED = {
    "walk": r"다녀왔|갔|했", "vet": r"다녀왔|갔|방문했", "grooming": r"했|받았",
}


_LABEL = {"walk": r"산책|산보", "vet": r"(?:동물)?병원", "grooming": r"미용"}
_ENDING = r"(?:어|어요|다|습니다|음)"
_REPAIR_GAP = r"[\s,.，;!。]+(?:아니요?|아니야|아냐)[\s,.，;!。]*"


def withdrawn_only(text: str, name: str, today: date) -> bool:
    """발화 전체가 날짜·주체 전환 없는 단일 완료 후 즉시 철회인 경우만 인정한다."""
    if len(text) > 80 or not re.search("아니|아냐", text):
        return False
    value = normalize("NFKC", text).strip()
    for kind, label in _LABEL.items():
        noun = rf"(?:{label})(?:을|를|도|은|는|에|엔)?\s*"
        action = rf"(?:{_ASSERTED[kind]}){_ENDING}"
        match = re.fullmatch(
            rf"({noun}{action}){_REPAIR_GAP}(?:{noun})?(?:안|못)\s*{action}[.!。]?", value,
        )
        if match:
            original = activities(match[1], name, today)
            return (len(original) == 1 and original[0].kind == kind
                    and not activities(value, name, today))
    return False


def _restatement(text: str, phrases: list[str], pos: int, value: str, today: date) -> Fact | None:
    """바로 앞 한 항목의 부정과 생략형 정정이 연속된 원문에 같이 있어야 한다."""
    start = pos - 1
    if start >= 0 and _REPAIR.fullmatch(compact(phrases[start])):
        start -= 1
    if start < 0:
        return None
    first = _DENIED.fullmatch(compact(phrases[start]))
    if first is None:
        return None
    label = _ACTIVITY.fullmatch(first["label"])
    if not label or not label.lastgroup:
        return None
    kind = label.lastgroup
    changed = first.group().endswith(("는데", "지만"))
    if changed and (first["day"] not in (None, "오늘") or not value.startswith(("방금", "지금", "결국"))):
        return None
    if not re.fullmatch(rf"(?:방금|지금|결국)?(?:{_ASSERTED[kind]}){_ENDING}", value):
        return None
    # 연결어·인용·다른 주체·날짜가 끼면 자동 연결하지 않는다.
    pattern = r"[\s,.，;!。]+".join(re.escape(p) for p in phrases[start:pos + 1])
    pair = re.search(pattern, text)
    if not pair or text.count(pair.group()) != 1:
        return None
    return Fact(kind, pair.group(), _date(first['day'] or '', today), True)


def activities(text: str, name: str, today: date) -> list[Fact]:
    """다른 대상의 이전·다음 동사를 해당 활동의 완료로 빌리지 않는다."""
    result: list[Fact] = []
    who: Subject = "pet"
    quote_open = False
    pending = False
    phrases = fragments(text)
    for pos, phrase in enumerate(phrases):
        value = compact(phrase)
        quoted = quote_open or bool(re.search(r"[“”‘’「」『』\"']", value))
        if len(re.findall(r"[“”‘’「」『』\"']", value)) % 2:
            quote_open = not quote_open
        marker = None if quoted else _REPAIR.match(value)
        correcting = not quoted and (pending or marker is not None)
        pending = False
        if marker:
            value = value[marker.end():]
            if not value:
                if pos + 1 < len(phrases):
                    pending = True
                elif who == "pet":
                    _withdraw(result, "", today)
                continue
        # 단독 정정 서두 자체로 바로 앞 사실을 지우지 않는다. 뒤에서 지목한
        # 같은 주체·날짜의 행동 한 건에만 완료 부정을 적용한다.
        if not quoted and _REPHRASE.fullmatch(value) and pos + 1 < len(phrases):
            pending = True
            continue
        events = list(_ACTIVITY.finditer(value))
        if not events:
            who = subject(value, name, who)
            if not quoted and who == "pet" and (correcting or value.startswith(("방금", "지금", "결국"))):
                restated = _restatement(text, phrases, pos, value, today)
                if restated:
                    result.append(restated)
                    continue
            if not quoted and who == "pet" and result and (
                _CORRECTION.search(value) or _RETRACT_PREVIOUS.search(value)
                or (correcting and _DENY_COMPLETION.match(value))
                or re.match(r"^(?:사실|실은)(?:안|못|않)", value)
            ):
                _withdraw(result, value, today)
            continue
        offset = 0
        for i, event in enumerate(events):
            end = events[i+1].start() if i+1 < len(events) else len(value)
            segment = value[offset:end]
            who = subject(value[offset:event.start()], name, who)
            kind = event.lastgroup
            assert kind
            tail = value[event.end():end]
            if not quoted and who == "pet" and result and (
                (correcting and _DENY_COMPLETION.match(tail))
                or _CORRECTION.search(segment) or re.search(r"아니라|아니고|잘못", segment)
            ):
                _withdraw(result, segment, today, kind, event.group())
            done = _COMPLETE[kind].match(tail)
            # 연결 어미만 있는 앞 활동은 뒤 서술이 같은 주체의 과거 완료일 때에만 인정한다.
            linked = (
                i + 1 < len(events)
                and re.fullmatch(_PRE + r"(?:다녀오고|하고)(?:저녁에|오후에|나서|바로)?(?:공원(?:에서)?|동네(?:에서)?)?", tail)
                and _truth(value) and _COMPLETE[events[i + 1].lastgroup].match(value[events[i + 1].end():])
            )
            if not quoted and who == "pet" and _truth(segment) and (done or linked):
                try:
                    day = _date(segment, today)
                except ValueError:
                    continue
                if day is None or day <= today:
                    result.append(Fact(kind, phrase, day))
            offset = event.end()
        who = subject(value, name, who)
    return result


def _mine_parts(text: str, name: str) -> list[str]:
    who: Subject = "pet"
    mine = []
    for phrase in fragments(text):
        who = subject(phrase, name, who)
        if who == "pet":
            mine.append(phrase)
    return mine


def duration_reply(phrase: str) -> bool:
    return bool(re.fullmatch(
        r"(?:(?:약|한|총|산책은?))?\d{1,3}(?:시간(?:\d{1,2}분)?|분)(?:정도|쯤)?"
        r"(?:산책)?(?:했어|했어요|했음|걸었어|이야|이에요|입니다|요)?", phrase,
    ))


def ground(
    result: RecordExtraction, text: str, name: str, today: date, *, actual_foods: set[str],
    warning_foods: set[str] | None = None,
) -> bool:
    """저장 가능한 후보만 남긴다. 이미 다른 판정에서 거절한 활동은 새로 만들지 않는다."""
    proofs = activities(text, name, today)
    mine = _mine_parts(text, name)
    statements = [p for p in mine if _truth(compact(p))]
    held = False
    accepted = []
    for row in result.activities:
        kind = row.activity_type
        hits = [p for p in proofs if p.kind == kind]
        # 비슷한 말이 반복된 경우 날짜까지 한 사건으로 묶일 때만 연결한다.
        if len(hits) > 1:
            hits = [p for p in hits if row.occurred_on == p.day]
        if len(hits) != 1:
            held = True
            continue
        hit = hits[0]
        title = compact(row.title)
        if kind == "other" and title not in compact(hit.phrase):
            held = True
            continue
        if title not in compact(hit.phrase):
            row.title = {"walk": "산책", "grooming": "미용", "vet": "병원 방문"}.get(kind, row.title)
        if row.description and compact(row.description) not in compact(hit.phrase):
            row.description = None
        row.occurred_on = hit.day
        if row.time_of_day and not re.search(r"아침|저녁|오전|오후|밤", hit.phrase):
            row.time_of_day = None
        if row.occurred_time and not re.search(r"\d+\s*(?:시|:)", hit.phrase):
            row.occurred_time = None
        if not any(
            (saved.activity_type, saved.occurred_on, saved.occurred_time, saved.time_of_day)
            == (row.activity_type, row.occurred_on, row.occurred_time, row.time_of_day)
            for saved in accepted
        ):
            accepted.append(row)
    result.activities = accepted

    # 건강/섭취는 활동과 달리 후보 자체의 주제까지 대조한다. 앞서 확인한 실제 섭취만 사용한다.
    notes = []
    for note in result.health_notes:
        summary = compact(note.content)
        if note.note_type == "other" and (
            summary in {food+"섭취" for food in actual_foods}
            or (actual_foods and note.content == text and any(s in summary for s in actual_foods))
        ):
            notes.append(note)
            continue
        marker = _NOTE[note.note_type]
        candidates = [part for part in statements if marker.search(compact(part)) and (
            summary in compact(part) or (note.content == text and compact(part) in summary)
        )]
        if len(candidates) == 1:
            if len(mine) != 1 or len(fragments(text)) != 1:
                note.content = candidates[0]
            notes.append(note)
        else:
            held = True
    result.health_notes = notes
    warnings = actual_foods if warning_foods is None else warning_foods
    kept = []
    for item in result.questions:
        if item.ate and (item.category != "food" or item.subject not in warnings):
            held = True
        elif item not in kept:
            kept.append(item)
    result.questions = kept
    if weight := result.weight:
        sources = [part for part in statements if any(
            weight.value == number for number in _numbers(compact(part))
        ) and not re.search(r"목표|사료|간식|먹였|먹었|섭취량|용량|투약", part)]
        if len(sources) != 1 or not 0 < weight.value <= (150000 if weight.unit == "g" else 150):
            result.weight = None
            held = True
    if result.answers_open_question and not duration_reply(compact(text).rstrip(".!")):
        result.answers_open_question = False
        held = True
    return held


def _numbers(value: str) -> Iterator[Decimal]:
    for number in re.findall(r"(?<![\d.])\d{1,6}(?:\.\d{1,5})?(?![\d.])", value):
        yield Decimal(number)
