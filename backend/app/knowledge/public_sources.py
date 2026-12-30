"""FR-073~075 음식·질병 안내용 공개 자료. 직접 작성한 한국어 요약과 원문 링크만 사용한다."""

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import date
from typing import Literal
from urllib.parse import urlsplit

_ASPCA = "https://www.aspca.org"
_FDA = "https://www.fda.gov/animal-veterinary/animal-health-literacy/"
_CORNELL = "https://www.vet.cornell.edu/departments-centers-and-institutes/"
_CATS = _CORNELL + "cornell-feline-health-center/health-information/feline-health-topics/"
_DOGS = _CORNELL + "riney-canine-health-center/canine-health-information/"
_COLLEGE = "Cornell University College of Veterinary Medicine"
_ORIGINS = {
    "ASPCA": (_ASPCA + "/news/", _ASPCA + "/pet-care/"),
    "FDA": (_FDA,),
    _COLLEGE: (_CORNELL,),
}
CHECKED = "2026-12-24"
Kind = Literal["food", "disease"]


@dataclass(frozen=True, slots=True)
class Page:
    key: str
    org: str
    title: str
    url: str
    published: str | None = None


@dataclass(frozen=True, slots=True)
class Passage:
    page: Page
    position: int
    species: Literal["dog", "cat", "both"]
    category: Kind
    topics: tuple[str, ...]
    facets: tuple[str, ...]
    evidence: str

    @property
    def identifier(self) -> str:
        return f"{self.page.key}.{self.position}"

    @property
    def search_text(self) -> str:
        animal = {"dog": "강아지", "cat": "고양이", "both": "강아지 고양이"}[self.species]
        return " ".join([animal, *self.topics, *self.facets, self.evidence])


_CHOCOLATE = Page(
    "chocolate", "ASPCA", "What to Do If Your Pet Gets into Chocolate",
    _ASPCA + "/news/what-do-if-your-pet-gets-chocolate", "2022-01-10",
)
_FOODS = Page(
    "people-foods", "ASPCA", "People Foods to Avoid Feeding Your Pets",
    _ASPCA + "/pet-care/aspca-poison-control/people-foods-avoid-feeding-your-pets",
)
_TOXINS = Page(
    "toxins", "ASPCA", "Not All Pets Are the Same: Why Species Matters for Pet Toxins",
    _ASPCA + "/news/not-all-pets-are-same-why-species-matters-pet-toxins", "2026-06-29",
)
_BBQ = Page(
    "bbq", "ASPCA", "What BBQ Staples are Dangerous to My Pet?",
    _ASPCA + "/news/what-bbq-staples-are-dangerous-my-pet", "2025-06-18",
)
_XYLITOL = Page("xylitol", "FDA", "Paws Off! Xylitol is Toxic to Dogs", _FDA + "paws-xylitol-toxic-dogs")
_OBJECTS = Page(
    "items", "FDA", "Potentially Dangerous Items for Your Pet", _FDA + "potentially-dangerous-items-your-pet",
)
_CAT_DIABETES = Page("cat-diabetes", _COLLEGE, "Feline Diabetes", _CATS + "feline-diabetes")
_DOG_DIABETES = Page("dog-diabetes", _COLLEGE, "Diabetes in dogs", _DOGS + "diabetes-dogs")
_PATELLA = Page("dog-patella", _COLLEGE, "Patellar luxation", _DOGS + "patellar-luxation")
_KIDNEY = Page("cat-kidney", _COLLEGE, "Chronic Kidney Disease", _CATS + "chronic-kidney-disease")

# 대상과 정보 종류가 다르면 같은 원문이라도 청크를 나눈다. 종·목적이 맞는 문장만 후보가 된다.
CATALOG = (
    Passage(_PATELLA, 1, "dog", "disease", ("슬개골탈구",), ("정보",),
            "개의 슬개골 탈구는 무릎뼈가 원래 놓인 허벅지뼈의 홈을 벗어나는 상태예요."),
    Passage(_CHOCOLATE, 1, "both", "food", ("초콜릿",), ("위험", "이유"),
            "개와 고양이는 초콜릿의 테오브로민에 민감해 초콜릿을 먹으면 위험할 수 있어요."),
    Passage(_CHOCOLATE, 2, "dog", "food", ("초콜릿",), ("증상",),
            "개가 초콜릿을 먹으면 구토나 설사, 심한 흥분이나 근육 떨림이 나타날 수 있어요."),
    Passage(_FOODS, 1, "both", "food", ("초콜릿", "커피", "카페인"), ("위험", "이유", "증상"),
            "초콜릿과 커피에 든 카페인 등의 메틸잔틴 성분은 반려동물에게 구토나 설사 같은 이상을 일으킬 수 있어요."),
    Passage(_FOODS, 2, "both", "food", ("양파", "마늘", "부추"), ("위험", "이유"),
            "양파와 마늘, 부추는 개와 고양이의 위장을 자극하고 적혈구를 손상할 수 있어요."),
    Passage(_FOODS, 3, "dog", "food", ("포도", "건포도"), ("위험",),
            "개는 포도와 건포도를 먹으면 신장이 손상될 수 있어요."),
    Passage(_TOXINS, 1, "cat", "food", ("양파", "마늘"), ("증상",),
            "고양이가 양파나 마늘을 먹으면 구토하거나 기운이 떨어지고 잇몸이 창백해질 수 있어요."),
    Passage(_TOXINS, 2, "dog", "food", ("자일리톨",), ("위험", "이유"),
            "개가 자일리톨을 먹으면 혈당이 낮아지거나 간이 손상될 수 있어요."),
    Passage(_TOXINS, 3, "dog", "food", ("포도", "건포도"), ("이유",),
            "개에게 포도와 건포도는 신장 손상 위험이 있고, 포도 속 주석산은 의심되는 원인 중 하나예요."),
    Passage(_BBQ, 1, "both", "food", ("양파", "마늘", "커피", "코코아"), ("예방",),
            "고기 양념이나 소스에도 반려동물에게 위험한 마늘, 양파, 코코아 가루, 커피 같은 재료가 들어갈 수 있어요."),
    Passage(_XYLITOL, 1, "dog", "food", ("자일리톨",), ("예방",),
            "개에게 위험한 자일리톨은 무설탕 껌뿐 아니라 구강 청결제나 치약에도 들어갈 수 있어요."),
    Passage(_XYLITOL, 2, "dog", "food", ("자일리톨",), ("증상",),
            "개의 자일리톨 중독에서는 구토, 기운 저하, 제대로 서거나 걷기 어려운 증상이 생길 수 있어요."),
    Passage(_OBJECTS, 1, "both", "food", ("아보카도씨", "옥수수속대", "뼈"), ("위험", "이유", "예방"),
            "아보카도 씨, 옥수수 속대, 뼈는 반려동물이 삼키면 식도나 위장관을 막을 수 있어요."),
    Passage(_CAT_DIABETES, 1, "cat", "disease", ("당뇨",), ("증상", "정보"),
            "당뇨병이 있는 고양이는 잘 먹는데도 살이 빠지거나 물을 더 마시고 소변을 더 많이 볼 수 있어요."),
    Passage(_CAT_DIABETES, 2, "cat", "disease", ("당뇨",), ("이유",),
            "고양이 당뇨병에서는 소변으로 빠져나가는 당과 함께 물도 많이 빠져나가 갈증과 소변량이 늘 수 있어요."),
    Passage(_CAT_DIABETES, 3, "cat", "disease", ("당뇨",), ("검사",),
            "고양이 당뇨병을 확인할 때는 증상과 혈액 및 소변 검사에서 당 수치가 계속 높은지를 함께 살펴요."),
    Passage(_DOG_DIABETES, 1, "dog", "disease", ("당뇨",), ("증상", "정보"),
            "개에서 당뇨병이 있을 때는 물을 더 찾거나 소변량이 늘고 몸무게가 줄 수 있어요."),
    Passage(_KIDNEY, 1, "cat", "disease", ("만성신장질환",), ("정보", "증상"),
            "고양이 만성 신장 질환은 초기에 뚜렷한 변화가 없기도 하며 소변량이나 마시는 물의 양이 늘 수 있어요."),
    Passage(_KIDNEY, 2, "cat", "disease", ("만성신장질환",), ("검사",),
            "고양이의 신장 기능은 보통 혈액 검사와 소변 검사를 함께 살펴보고 검사 하나만으로는 전부 판단하기 어려워요."),
)


def catalog_digest(entries: tuple[Passage, ...]) -> str:
    """출처, 날짜, 종, 질문 범위, 요약, 순서 중 하나라도 달라지면 이전 색인을 거부한다."""
    pages: dict[str, Page] = {}
    seen: set[str] = set()
    if not entries or len(entries) > 100:
        raise ValueError("invalid_catalog")
    for item in entries:
        page = item.page
        parts = urlsplit(page.url)
        if (
            not page.url.startswith(_ORIGINS.get(page.org, ())) or not page.title.strip()
            or parts.query or parts.fragment or parts.username or parts.password or parts.port
            or page.url != parts.geturl() or ".." in parts.path or "%" in page.url
            or page.published and date.fromisoformat(page.published) > date.fromisoformat(CHECKED)
            or pages.setdefault(page.key, page) != page or item.identifier in seen
            or item.position <= 0 or item.species not in {"dog", "cat", "both"}
            or item.category not in {"food", "disease"} or not item.topics or not item.facets
            or not item.evidence.strip() or len(item.search_text) > 300
        ):
            raise ValueError("invalid_source")
        seen.add(item.identifier)
    material = json.dumps([CHECKED, *map(asdict, entries)], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(material.encode("utf8")).hexdigest()


_EXPECTED = catalog_digest(CATALOG)
_PURPOSE = {
    "검사": r"검사|어떻게알아|진단방법",
    "예방": r"예방|피하|주의할|막으|숨은",
    "증상": r"증상|징후|신호|나타나|증세",
    "이유": r"원인|왜|이유",
}
_UNSUPPORTED = re.compile(
    r"치료|약물|처방|진단해|수술|용량|얼마나|몇(?:알|개|g|그램)|치사|확률|"
    r"어느병원|병원비|비용|예후|수명|사진|[0-9]|추천|먹는법|응급처치"
)


def purpose(text: str, species: str, subject: str, category: Kind) -> str | None:
    """근거 분류용 고정 문자열만 생성한다. 임의의 입력 내용은 검색어에 넣지 않는다."""
    value = re.sub(r"\s+", "", text).replace("초콜렛", "초콜릿")
    conflict = "고양이|냥이|반려묘" if species == "dog" else r"강아지|반려견|(?:^|우리)개[가도는에]"
    if (subject not in value or re.search(conflict, value) or _UNSUPPORTED.search(value)
            or not any(p.category == category and subject in p.topics for p in CATALOG)
            and not (category == "disease" and subject == "관절염")):
        return None
    wanted = {label for label, pattern in _PURPOSE.items() if re.search(pattern, value)}
    if len(wanted) > 1:
        return None
    if wanted:
        return wanted.pop()
    if category == "food" and re.search(r"먹|줘도|줘두|급여|위험|안전|괜찮|유해|중독", value):
        return "위험"
    if category == "disease" and re.search(r"뭐|무엇|정보|뜻|알려|대해|설명|궁금", value):
        return "정보"
    return None


def lookup(species: str, subject: str, category: Kind, facet: str) -> Passage | None:
    """종과 주제, 목적이 모두 맞는 항목만 쓴다. 더 구체적인 주제의 근거가 하나일 때만 바로 고른다."""
    if catalog_digest(CATALOG) != _EXPECTED:
        raise ValueError("catalog_changed")
    candidates = [
        p for p in CATALOG if p.species in ("both", species) and p.category == category
        and subject in p.topics and facet in p.facets
    ]
    if not candidates:
        return None
    def rank(item: Passage) -> tuple[bool, int, int]:
        return item.species == "both", len(item.topics), len(item.facets)
    chosen = min(candidates, key=rank)
    # 같은 주제·내용 범위의 중복 페이지는 직접 선택하지 않는다.
    if sum(rank(item) == rank(chosen) for item in candidates) != 1:
        return None
    return chosen
