"""채팅의 명확한 복약 사실과 사용자의 알림 요청만 처리한다."""

import re
from datetime import datetime, time, timedelta

from sqlalchemy import select

from app.chat.cards import notice
from app.core.clock import KST
from app.pets.models import Pet
from app.schedules.models import Schedule, ScheduleOccurrence

TITLE = "복약 확인 · 채팅"
DAILY = "FREQ=DAILY"
DAY = timedelta(days=1)
CLOCK = re.compile(r"(오전|오후|아침|저녁|밤|새벽)?(\d+)(?:시(?:(\d+)분|반)?|:(\d+))")
HELP = "예) 약 알림을 오후 7시로 바꿔줘 / 약 알림 꺼줘"


def intent(content, name):
    text = re.sub(r"[\s()]", "", content)
    if not re.search(r"약(?!속|국|간)|복용", text) or re.search(
        r"예약|약속|약간|약국만", text
    ):
        return None
    if re.search(
        r"부작용|무슨약|종류|가격|용량|방법|어떻게|얼마|알려줘야|보호자|보호자도|제가|내약|제약|다먹었어도|중단하지|하지않|말라고|아니라|생각|할텐데|할까|할수있|먹어야할|처방받을|처방받으|처방받고싶|나중에|어제|지난|전에|예전|내가|나는|저는|엄마|아빠|친구|남의|다른|이웃|사람|라고|대신|다면|했었|[\"“”']|할까|해야할|할지|일까|해야돼\?|되나|먹어도|먹이면|있으면|아니|않았|못했|안받|안먹|취소하지|끄지|말아",
        text,
    ):
        return None
    # 금지·추측·간접 질문은 생성·변경·해제 의도보다 먼저 배제한다.
    if re.search(
        r"는지|인지|건지|일지|여부|냐고|느냐|냐[.!…]*$|물었|물어|질문|확인해|맞을까|맞는가|맞아[.!…]*$"
        r"|지(?:는|도)?(?:마|말|않|못)|궁금|야(?:하나|하니|하나요|되니|할까|되나요|돼요[?？])"
        r"|인가요|맞나요|할까요|해야해요[?？]|필요한지|해야하는|해야될지|했는지|됐는지"
        r"|(?:안|못)(?:등록|설정|변경|해제|취소|미뤄|받|타|먹|처방|했|할|할래|해야|켜|꺼)"
        r"|(?:등록|설정|변경|취소|해제|삭제|중단|종료|미루기)(?:은|는|을|를)?(?:안|못|말|하지|할생각없)"
        r"|(?:받았|타왔|처방받았|먹어야)(?:다는|다고|단|으면|다면|던|지만|했었)|아닐|아닙|모르겠|할건지",
        text,
    ):
        return None
    request = re.search(
        r"알[람림]|(?:시|분|시간)(?:에)?알려|리마인|등록|바꿔|변경|설정|맞춰", text
    )
    stop = re.search(
        r"(?:약|복용)(?:을|은|이|하는걸)?(?:다먹었|중단|중지|끝났|그만|끊었|먹을필요없)|(?:알림|알람|리마인더)(?:을|은|이|도|좀|를|는)?(?:중단|중지|그만|안해도|꺼줘|꺼주세요|취소|삭제|해제|종료|필요없)",
        text,
    )
    if ("?" in text or "？" in text) and not re.search("해줄래|해줄수|알려줄래", text):
        return None
    if name not in text and not re.match(
        r"(?:우리(?:강아지|고양이|애|아이)|오늘(?:부터)?|내일부터|매일|아침|저녁|오전|오후|[0-9:시분]|복용|약|복약|동물병원)+",
        text,
    ):
        return None
    # 키워드만으로 일정을 바꾸지 않는다. 확인된 진술·지시의 끝맺음이 필요하다.
    ending = text.rstrip(".!。…~")
    directive = re.search(
        r"(?:(?:등록|설정|취소|삭제|해제|변경|종료|중지|중단|추가)(?:해|해줘|해주세요|해줄래|부탁해|부탁드립니다)?"
        r"|(?:켜|꺼|바꿔|맞춰|알려|잡아|해|보내)(?:줘|주세요|줄래|줄수있어)|(?:알림|알람)부탁해)(?:요)?[?？]?$",
        ending,
    )
    if stop and (request or name in text or "복약" in text):
        if not directive and not re.search(
            r"(?:다먹었|끝났|끊었|필요없)(?:어|다|어요|습니다)$", ending
        ):
            return None
        return "stop", None
    if re.search(
        r"않|없|안타|안해|안줘|아직|려면|먹었|했는데|했지만|안돼|아닌|먹어야하나|말고는",
        text,
    ):
        return None
    fact = re.search(
        r"약(?:을)?(?:타왔|타옴|탔어|받았|받아왔|처방받|지어왔|먹어야|먹여야|먹이기시작|챙겨야|복용해야)|(?:복약|복용)(?:을)?(?:해야|시작)",
        text,
    )
    if not fact:
        if not request:
            return None
        if not directive and not re.search(
            r"\d(?:시|분|시반|:\d\d)(?:로|에)?$", ending
        ):
            return None
    elif not directive and not re.search(
        r"(?:(?:타왔|받았|받아왔|지어왔|탔|시작했)(?:어|다|어요|습니다|음|네)|타옴"
        r"|(?:먹어야|먹여야|챙겨야|해야)(?:돼|해|해요|돼요|한다|합니다|됩니다|됨|함|겠어))$",
        ending,
    ):
        return None
    if (
        (not request or fact)
        and name not in text
        and not re.search("우리(?:강아지|고양이|애|아이)|동물병원", text)
    ):
        return "who", None
    clocks = list(CLOCK.finditer(text))
    if len(clocks) > 1 or re.search(
        r"두번|세번|\d+번|[회일주]간|며칠|일주일|\d+일|까지|모레|다음|오늘만|마다|한번만|[월화수목금토일]요일",
        text,
    ):
        return "ask", None
    if not clocks:
        if re.search(r"아침|저녁|오후|오전|새벽|밤|분|시(?!작)|변경|바꿔", text):
            return "ask", None
        return ("set" if request else "auto"), None
    match = clocks[0]
    period, h, m, colon = match.groups()
    h, m = (
        int(h[:4]),
        int((m or colon or ("30" if match[0].endswith("반") else "0"))[:4]),
    )
    if (
        (period and not 1 <= h <= 12)
        or h >= 24
        or m >= 60
        or (not period and not colon and 1 <= h <= 12)
        or re.search(r"\d|분|반|간", text[match.end() :])
    ):
        return "ask", None
    if period:
        h = h % 12 + (12 if period in ("오후", "저녁", "밤") else 0)
    return "set", time(h, m)


def plan(session, schedule, day):
    row = session.scalar(
        select(ScheduleOccurrence).filter_by(schedule_id=schedule.id, original_date=day)
    )
    if row is None:
        row = ScheduleOccurrence(
            schedule_id=schedule.id, original_date=day, occurs_on=day
        )
        session.add(row)
    row.status = "planned"
    row.start_time = schedule.start_time
    row.remind_at = datetime.combine(day, schedule.start_time, KST)
    schedule.generated_until = max(day, schedule.generated_until)
    return row


def medicate(session, *, user, pet, message, today, now):
    decision = intent(message.content, pet.name)
    if not decision or message.role != "user" or user.status != "active":
        return []
    action, clock = decision
    if action == "who":
        return [
            notice(
                "누구의 약인지 확인이 필요해 알림을 등록하지 않았어요.",
                f"반려동물 약이라면 {pet.name} 약 먹어야 돼처럼 이름과 함께 보내 주세요.",
            )
        ]
    if action == "ask":
        return [
            notice(
                "복약 알림은 바꾸지 않았어요. 매일 알릴 시각 한 개를 알려주세요.", HELP
            )
        ]
    if not session.scalar(
        select(Pet.id)
        .filter_by(id=pet.id, user_id=user.id, status="living")
        .with_for_update()
    ):
        return []
    rows = session.scalars(
        select(Schedule)
        .filter_by(user_id=user.id, pet_id=pet.id, schedule_type="medication")
        .where((Schedule.ends_on.is_(None)) | (Schedule.ends_on >= today))
        .with_for_update()
    ).all()
    if len(rows) > 1 or (
        rows and (rows[0].title != TITLE or rows[0].rrule not in (DAILY, None))
    ):
        return [
            notice(
                "다른 복약 일정이 있어 변경하지 않았어요. 기존 일정을 확인해 주세요."
            )
        ]
    schedule = rows[0] if rows else None
    if action == "stop" and not schedule:
        return [notice("등록된 복약 알림이 없어요.")]
    if schedule and not schedule.rrule and action == "auto":
        return [
            notice(
                "복약 알림은 꺼져 있어요. 다시 받으려면 ‘약 알림 켜줘’라고 보내세요."
            )
        ]
    label = "등록했어요"
    if schedule:
        label = (
            "유지했어요"
            if schedule.rrule and (not clock or clock == schedule.start_time)
            else "변경했어요"
        )
        pending = session.scalars(
            select(ScheduleOccurrence)
            .filter_by(schedule_id=schedule.id, status="planned")
            .where(ScheduleOccurrence.remind_at.is_not(None))
        ).all()
        if action == "stop":
            schedule.rrule = None
            for item in pending:
                item.status = "skipped"
                item.remind_at = None
            return [notice("매일 복약 알림을 껐어요.")]
        if label == "유지했어요" and pending:
            return [
                notice(
                    "기존 복약 알림을 유지했어요.",
                    f"다음 알림은 {pending[0].occurs_on} {schedule.start_time:%H:%M} (한국 시간)예요. {HELP}",
                )
            ]
        for item in pending:
            item.status = "skipped"
            item.remind_at = None
    else:
        schedule = Schedule(
            user_id=user.id,
            pet_id=pet.id,
            created_by=user.id,
            title=TITLE,
            schedule_type="medication",
            starts_on=today,
            generated_until=today,
            source_message_id=message.id,
        )
        session.add(schedule)
    schedule.start_time = clock or schedule.start_time or time(6)
    schedule.rrule = DAILY
    session.flush()
    sent = session.scalar(
        select(ScheduleOccurrence.id).filter_by(
            schedule_id=schedule.id,
            original_date=today,
            status="planned",
            remind_at=None,
        )
    )
    day = (
        today + DAY
        if sent
        or "내일" in message.content
        or datetime.combine(today, schedule.start_time, KST) <= now
        else today
    )
    plan(session, schedule, day)
    session.flush()
    return [
        notice(
            f"매일 복약 확인 알림을 {label}",
            f"다음 알림은 {day} {schedule.start_time:%H:%M} (한국 시간)예요. {HELP}",
        )
    ]
