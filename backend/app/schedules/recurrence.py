"""반복 규칙 계산 (FR-065, 066). 매일·매주·매월·매년과 간격만 지원한다."""

import calendar
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

Frequency = Literal["DAILY", "WEEKLY", "MONTHLY", "YEARLY"]

_WEEKDAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_WEEKDAY_NAMES = "월화수목금토일"
MAX_INTERVAL = 99


@dataclass(frozen=True)
class Rule:
    frequency: Frequency
    interval: int = 1
    weekdays: tuple[int, ...] = ()  # WEEKLY에서만. 월요일이 0. 비어 있으면 시작일의 요일
    month_day: int | None = None  # MONTHLY에서만. 비어 있으면 시작일의 날짜


def parse_rule(text: str) -> Rule:
    """RFC 5545 문자열을 읽는다. 지원하지 않는 값이면 ValueError."""
    parts: dict[str, str] = {}
    for part in text.strip().upper().removeprefix("RRULE:").rstrip(";").split(";"):
        name, separator, value = part.partition("=")
        if not separator or not value or name in parts:
            raise ValueError("invalid rrule")
        parts[name] = value
    frequency = parts.pop("FREQ", "")
    if frequency not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY"):
        raise ValueError("unsupported frequency")
    interval = int(parts.pop("INTERVAL", "1"))
    weekdays: tuple[int, ...] = ()
    month_day = None
    if frequency == "WEEKLY" and "BYDAY" in parts:
        weekdays = tuple(sorted({_WEEKDAYS.index(day) for day in parts.pop("BYDAY").split(",")}))
    if frequency == "MONTHLY" and "BYMONTHDAY" in parts:
        month_day = int(parts.pop("BYMONTHDAY"))
    if parts or not 1 <= interval <= MAX_INTERVAL or not 1 <= (month_day or 1) <= 31:
        raise ValueError("unsupported rrule")
    return Rule(frequency, interval, weekdays, month_day)


def format_rule(rule: Rule) -> str:
    parts = [f"FREQ={rule.frequency}"]
    if rule.interval > 1:
        parts.append(f"INTERVAL={rule.interval}")
    if rule.weekdays:
        parts.append("BYDAY=" + ",".join(_WEEKDAYS[day] for day in rule.weekdays))
    if rule.month_day:
        parts.append(f"BYMONTHDAY={rule.month_day}")
    return ";".join(parts)


def clamp_day(year: int, month: int, day: int) -> date:
    """그 달에 없는 날짜면 말일을 준다."""
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def _all_dates(start: date, rule: Rule) -> Iterator[date]:
    """시작일 이후의 날짜를 끝없이 준다. 매달 원래 지정일로 계산해 말일 뒤에 원래 날짜로 돌아간다."""
    if rule.frequency == "DAILY":
        while True:
            yield start
            start += timedelta(days=rule.interval)
    if rule.frequency == "WEEKLY":
        monday = start - timedelta(days=start.weekday())
        days = rule.weekdays or (start.weekday(),)
        while True:
            for day in days:
                if (found := monday + timedelta(days=day)) >= start:
                    yield found
            monday += timedelta(weeks=rule.interval)
    step = rule.interval * (12 if rule.frequency == "YEARLY" else 1)
    wanted = rule.month_day or start.day
    index = start.year * 12 + start.month - 1
    while True:
        found = clamp_day(index // 12, index % 12 + 1, wanted)
        if found >= start:
            yield found
        index += step


def dates_between(start: date, rule: Rule | None, first: date, last: date) -> list[date]:
    """first부터 last까지(둘 다 포함)의 회차 날짜. 규칙이 없으면 시작일 하루이다."""
    if rule is None:
        return [start] if first <= start <= last else []
    found = []
    for day in _all_dates(start, rule):
        if day > last:
            return found
        if day >= first:
            found.append(day)
    return found


def first_date(start: date, rule: Rule | None) -> date:
    return next(_all_dates(start, rule)) if rule else start


def describe(rule: Rule, start: date) -> str:
    """화면에 보여줄 문구. 예: 매월 10일, 2주마다 화요일"""
    count = rule.interval
    if rule.frequency == "DAILY":
        return "매일" if count == 1 else f"{count}일마다"
    if rule.frequency == "WEEKLY":
        days = "·".join(_WEEKDAY_NAMES[day] for day in rule.weekdays or (start.weekday(),))
        return f"{'매주' if count == 1 else f'{count}주마다'} {days}요일"
    if rule.frequency == "MONTHLY":
        day = rule.month_day or start.day
        prefix = "매월" if count == 1 else f"{count}개월마다"
        return f"{prefix} {day}일" + (" (없으면 말일)" if day > 28 else "")
    prefix = "매년" if count == 1 else f"{count}년마다"
    note = " (없으면 말일)" if (start.month, start.day) == (2, 29) else ""
    return f"{prefix} {start.month}월 {start.day}일{note}"
