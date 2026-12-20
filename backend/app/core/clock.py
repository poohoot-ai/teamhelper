"""'오늘'은 항상 한국 시각으로 계산한다 (DB 설계서 2장)."""

from datetime import date, datetime, timedelta, timezone

KST = timezone(timedelta(hours=9), "KST")


def today_kst() -> date:
    return datetime.now(KST).date()
