"""챗봇 답변 메시지와 문장 만들기 (화면설계서 SCR-03 '답변 말풍선과 결과 카드').

답변은 받아주는 말, 저장 결과, 다음 제안 순서이다. 문장은 AI로 만들지 않고 아래에서 고른다.
- 일상 이야기는 상황마다 3개 이상 두고, 바로 앞 답변에 쓴 문장은 피한다.
- 증상, 투약, 병원 이야기는 정해진 문구만 쓴다. 안심시키거나 판단하지 않는다 (NFR-020).
- 보호자가 말하지 않은 시간, 장소, 기분은 넣지 않는다.
"""

import random
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy.orm import Session

from app.chat.models import Conversation, Message
from app.chat.schemas import Card, Source

SavedKind = Literal[
    "walk", "grooming", "other", "vet", "weight", "symptom", "medication", "note", "photo", "answer"
]
TalkKind = Literal["hello", "thanks", "tired", "happy"]

# {name} 초코, {with_name} 초코와, {when} "저녁에 " 또는 빈칸, {spent} 40분이나
WALK_TIMED = (
    "{when}{spent} 함께 걸으셨군요. 이야기만 들어도 마음이 포근해져요.",
    "{with_name} {when}{spent} 걸으셨네요. 곁에서 함께해 주셔서 고마워요.",
    "{when}{spent} 산책하고 오셨군요. 애쓰셨어요, 이제 편히 쉬세요.",
)
OPENINGS: dict[str, tuple[str, ...]] = {
    "walk": (
        "{when}{with_name} 산책하고 오셨군요. 함께 걷는 시간은 참 소중하지요.",
        "{when}{with_name} 함께 걸으셨네요. 듣기만 해도 마음이 따뜻해져요.",
        "{when}{name} 산책을 챙겨 주셨네요. 곁에서 돌봐 주셔서 고마워요.",
    ),
    "grooming": (
        "{name} 미용을 챙겨 주셨군요. 돌보는 손길이 참 다정해요.",
        "{name} 미용하는 날이었네요. 곁에서 챙겨 주시느라 애쓰셨어요.",
        "{name} 미용을 하고 왔군요. 아껴 주시는 마음이 느껴져요.",
    ),
    "other": (
        "{name}에게 그런 일이 있었군요. 들려주셔서 고마워요.",
        "{name} 이야기를 나눠 주셨네요. 하나하나 다 소중해요.",
        "{name}의 하루를 들려주셨군요. 마음에 잘 담아 둘게요.",
    ),
    "weight": (
        "{name} 몸무게를 재 주셨군요. 작은 것까지 살펴 주시는 마음이 따뜻해요.",
        "{name} 몸무게를 챙겨 주셨네요. 세심하게 돌봐 주셔서 고마워요.",
        "{name} 몸무게를 알려 주셨네요. 재느라 애쓰셨어요.",
    ),
    "photo": (
        "{name} 사진을 보내 주셨네요. 소중한 순간을 나눠 주셔서 고마워요.",
        "{name}의 한때를 담아 주셨군요. 이렇게 나눠 주셔서 고마워요.",
        "{name} 사진을 건네주셨네요. 함께 볼 수 있어 기뻐요.",
    ),
    # 병원 이야기의 답일 수도 있어 기쁘다는 말은 넣지 않는다.
    "answer": (
        "그랬군요. 들려주셔서 고마워요.",
        "그런 일이 있었군요. 이야기해 주셔서 고마워요.",
        "하나 더 들려주셨네요. 마음에 잘 담아 둘게요.",
    ),
}
SUGGESTIONS: dict[str, tuple[str, ...]] = {
    "walk": (
        "산책길에 찍은 사진이 있으면 함께 간직해 둘게요.",
        "생각나는 장면이 있으면 사진으로도 남겨 주세요.",
        "그날의 사진도 편하실 때 보여 주세요.",
    ),
    "grooming": (
        "미용한 모습도 편하실 때 보여 주세요.",
        "사진이 있으면 이 모습도 함께 간직해 둘게요.",
        "달라진 모습을 사진으로도 남겨 주세요.",
    ),
    "other": (
        "사진이 있으면 이야기와 함께 간직해 둘게요.",
        "더 들려주고 싶은 이야기가 있으면 천천히 말해 주세요.",
        "떠오르는 이야기가 있으면 언제든 들려주세요.",
    ),
    "weight": (
        "다음에 잰 몸무게도 알려 주시면 이어서 챙겨 둘게요.",
        "오늘 하루 이야기도 편하게 들려주세요.",
        "다른 이야기도 언제든 기다리고 있을게요.",
    ),
}
# 기록할 것이 없는 말. 한 문장으로 받고 할 수 있는 일을 알려 준다. 기록은 만들지 않는다.
TALK: dict[str, tuple[str, ...]] = {
    "hello": (
        "안녕하세요, 와 주셔서 반가워요.",
        "어서 오세요, 기다리고 있었어요.",
        "반가워요, 편하게 쉬어 가세요.",
    ),
    "thanks": (
        "저야말로 이야기를 나눠 주셔서 고마워요.",
        "그렇게 말씀해 주시니 마음이 따뜻해져요.",
        "곁에서 도울 수 있어 저도 기뻐요.",
    ),
    "tired": (
        "오늘 하루도 정말 애쓰셨어요.",
        "많이 지치셨을 텐데 이렇게 와 주셔서 고마워요.",
        "힘드셨지요, 여기서는 잠시 마음을 내려놓으세요.",
    ),
    "happy": (
        "기쁜 마음을 나눠 주셔서 저까지 따뜻해져요.",
        "듣는 저도 절로 미소가 지어져요.",
        "좋은 일이 있으셨군요, 저도 함께 기뻐요.",
    ),
}
GUIDES = (
    "오늘 {with_name} 있었던 일을 들려주시면 소중히 남겨 둘게요.",
    "{name}의 산책, 미용, 건강 이야기를 들려주시면 차곡차곡 모아 둘게요.",
    "{name}의 하루를 글이나 사진으로 편하게 들려주세요.",
)

# 아래는 정해진 문구이다. 표현을 바꿔 쓰지 않는다.
VET_OPENING = "병원에 다녀오시느라 애쓰셨어요."
SYMPTOM_ADVICE = "걱정되면 동물병원에 상담해 주세요."

_NAMES = {
    "walk": "산책 이야기",
    "grooming": "미용 이야기",
    "other": "이야기",
    "vet": "병원 이야기",
    "weight": "몸무게",
    "symptom": "건강 메모",
    "medication": "건강 메모",
    "note": "건강 메모",
}
_HEALTH = {"symptom", "medication", "note"}
_TIMES = {"morning": "아침에 ", "afternoon": "오후에 ", "evening": "저녁에 "}
_WALKED = re.compile(
    r"(\d+\s*시간(?:\s*\d+\s*분|\s*반)?|\d+\s*분|한\s*시간(?:\s*반)?)\s*"
    r"(?:동안|정도|쯤|넘게)?\s*(?:산책|걸었|걷)"
)
# 산책 이야기에 다친 일이 섞이면 밝게 받지 않는다.
_HURT = re.compile(
    r"다쳤|다쳐|다친|아파(?!트)|아프|아팠|피가|피를|쓰러|기절|절뚝|경련|발작|물렸|토했|토하|"
    r"구토|설사|기침|헐떡|떨어졌|기운이?\s*없|죽었|무지개\s*다리|하늘나라"
)


@dataclass(frozen=True)
class Saved:
    """이번 메시지로 실제 저장한 것 하나."""

    kind: SavedKind
    value: str | None = None  # 말풍선에 보여줄 저장된 값 (예: 4.5kg)
    time_of_day: str | None = None


def josa(word: str, final: str, no_final: str) -> str:
    """마지막 글자에 받침이 있으면 final, 없으면 no_final을 붙인다."""
    last = word[-1:]
    has_final = "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 != 0
    return word + (final if has_final else no_final)


def pick(options: Sequence[str], previous: str = "") -> str:
    """바로 앞 답변에 나온 문장은 빼고 고른다."""
    fresh = [option for option in options if option not in previous]
    return random.choice(fresh or list(options))


def filled(options: Sequence[str], pet_name: str, **values: str) -> list[str]:
    words = {"name": pet_name, "with_name": josa(pet_name, "과", "와"), **values}
    return [option.format(**words) for option in options]


def record_reply(
    saved: Sequence[Saved], text: str, pet_name: str, *, question: str = "", previous: str = ""
) -> str:
    """저장한 기록의 답변. 물어볼 것이 있으면 그것만 묻고 다른 제안은 하지 않는다."""
    kinds = [item.kind for item in saved]
    is_calm = bool(_HEALTH & set(kinds)) or bool(_HURT.search(text))
    opening = "" if is_calm else _opening(saved, text, pet_name, previous)
    # 받아주는 말에 이름이 나왔으면 저장 결과에서 되풀이하지 않는다.
    owner = "" if pet_name in opening else f"{pet_name}의 "
    parts = [opening, _result(saved, owner)]
    if "symptom" in kinds or _HURT.search(text):
        parts.append(SYMPTOM_ADVICE)
    if question:
        parts.append(question)
    elif not is_calm and "photo" not in kinds and (options := SUGGESTIONS.get(kinds[0])):
        parts.append(pick(options, previous))
    return " ".join(part for part in parts if part)


def talk_reply(kind: TalkKind, pet_name: str, previous: str = "") -> str:
    """인사와 감정 표현의 답변."""
    return f"{pick(TALK[kind], previous)} {pick(filled(GUIDES, pet_name), previous)}"


def _opening(saved: Sequence[Saved], text: str, pet_name: str, previous: str) -> str:
    first = saved[0]
    if any(item.kind == "vet" for item in saved):
        return VET_OPENING
    when = _TIMES.get(first.time_of_day or "", "")
    options = OPENINGS[first.kind]
    if first.kind == "walk":
        # 산책이나 시간이 여러 개면 어느 산책의 시간인지 알 수 없어 넣지 않는다.
        spent = _WALKED.findall(text)
        if len(spent) == 1 and sum(item.kind == "walk" for item in saved) == 1:
            return pick(filled(WALK_TIMED, pet_name, when=when, spent=_spent(spent[0])), previous)
    return pick(filled(options, pet_name, when=when), previous)


def _result(saved: Sequence[Saved], owner: str) -> str:
    """저장한 것만 말한다. 사진은 확인이 끝나기 전이라 저장했다고 하지 않는다."""
    if saved[0].kind == "answer":
        return "방금 남긴 기록에 잘 더해 뒀어요."
    names = list(dict.fromkeys(_name(item) for item in saved if item.kind in _NAMES))
    lines = []
    if names == ["건강 메모"]:
        lines.append("건강 메모에 남겼어요.")
    elif names:
        last = josa(names[-1].split("(")[0], "을", "를")[-1]
        lines.append(f"{owner}{', '.join(names)}{last} 잘 남겨 뒀어요.")
    if any(item.kind == "photo" for item in saved):
        lines.append("사진은 찬찬히 확인하고 있어요.")
    return " ".join(lines)


def _name(item: Saved) -> str:
    name = _NAMES[item.kind]
    return f"{name}({item.value})" if item.value else name


def _spent(length: str) -> str:
    """30분이 넘으면 "40분이나"처럼 알아준다. 짧아도 짧다고 하지 않는다."""
    length = " ".join(length.split())
    minutes = re.fullmatch(r"(\d+)\s*분", length)
    return length if minutes and int(minutes[1]) < 30 else josa(length, "이나", "나")


# --- 메시지 저장 ---


def add_reply(
    session: Session,
    conversation: Conversation,
    cards: Sequence[Card],
    after: datetime,
    sources: Sequence[Source] = (),
) -> Message:
    """after보다 늦은 시각을 넣어, 조회할 때 답변이 항상 질문 뒤에 오게 한다."""
    answered_at = max(datetime.now(UTC), after + timedelta(milliseconds=1))
    message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=" ".join(_sentence(card.title) for card in cards),
        result={
            "cards": [card.model_dump(mode="json") for card in cards],
            "sources": [source.model_dump(mode="json") for source in sources],
        },
        created_at=answered_at,
    )
    session.add(message)
    conversation.last_message_at = answered_at
    session.flush()
    return message


def _sentence(text: str) -> str:
    return text if text.endswith((".", "?", "!")) else f"{text}."
