from datetime import datetime, time
from uuid import UUID

import pytest
from sqlalchemy import select

from app.auth.models import User
from app.chat.models import Conversation, Message
from app.core.clock import KST
from app.notifications.medication import deliver
from app.pets.models import Pet
from app.schedules.medication import DAY, intent, medicate
from app.schedules.models import Schedule, ScheduleOccurrence

PATH = "/notifications/medication"


@pytest.mark.parametrize(
    "text",
    [
        "초코랑 오늘 병원가서 약 타왔다.",
        "초코(오늘부터) 약 먹어야 돼.",
        "초코가 약을 처방받았어",
        "초코 약 먹여야 해",
    ],
)
def test_auto(text):
    assert intent(text, "초코") == ("auto", None)


@pytest.mark.parametrize(
    "text",
    [
        "어제 초코랑 약 타왔어",
        "다른 강아지가 약 먹어야 돼",
        "나는 약 먹어야 돼",
        "초코 약 먹었어",
        "초코 약 먹어야 돼?",
        "초코 약 안 먹어도 돼",
        "초코 약속 변경해",
        "약 부작용 알려줘",
        "초코가 약 처방받을까",
        "오늘 병원 다녀왔어",
    ],
)
def test_ignore(text):
    assert intent(text, "초코") is None


@pytest.mark.parametrize(
    "text",
    [
        "약 알림 7시",
        "약 알림 26시",
        "약 알림 10:61",
        "초코 3일간 약 먹어야 돼",
        "약 알림 07:00 19:00",
    ],
)
def test_ask(text):
    assert intent(text, "초코") == ("ask", None)


NO_CHANGE = [
    "초코 약 먹어야 하는 건가",
    "초코 약 먹어야 하는 걸까",
    "초코 약 먹어야 하는가",
    "초코 약 받아왔니",
    "초코 약 알림 해제했나요",
    "초코 약 알림 등록할까",
    "초코는 약을 받았는지 확인해 줘",
    "초코 약을 먹어야 하냐고 물었어",
    "초코가 약을 처방받았는지 알려줘",
    "초코 약 복용해야 맞는지",
    "초코 약 알림이 켜졌는지",
    "초코 약 받은 건지",
    "초코 약 수령 여부",
    "초코 약 알림 등록 여부 알려 줘",
    "초코 약 먹어야 하는 건가요",
    "초코 약 알림 등록하지 마",
    "초코를 위해 약 알림을 오후 7시로 설정하지 마",
    "초코 약 먹어야 하는지 궁금해",
    "초코 약 알림 바꾸지 마",
    "초코 약 알림 취소하지 말아 줘",
    "초코 약 알림 해제하지 마",
    "초코 약 알림 미루지 마",
    "초코 약 알림 끄지 마",
    "초코 약을 처방받지 않았어",
    "초코 약 알림 종료하지 말아줘",
    "초코 약 먹어야 되나요",
    "초코 약 알림이 설정됐는지 알고 싶어",
]


@pytest.mark.parametrize("text", NO_CHANGE)
def test_negative_or_question(text):
    assert intent(text, "초코") is None


def test_explicit_changes():
    assert intent("초코 약 알림 오후 7시로 등록해 줘", "초코") == ("set", time(19))
    assert intent("초코 약 알림 등록해 줘", "초코") == ("set", None)
    assert intent("초코를 위해 약 알림을 오후 7시로 설정해 줘", "초코") == (
        "set",
        time(19),
    )
    assert intent("초코 약 알림 해제해 줘", "초코") == ("stop", None)


def test_daily(member, new_member, browser, engine):
    from sqlalchemy.orm import Session

    other = new_member()
    talk = member.talk()
    today = datetime.now(KST).date()

    def moment(hour):
        return datetime.combine(today, time(hour), KST)

    def say(text, hour, expected=True):
        with Session(engine) as session, session.begin():
            conversation = session.get(Conversation, UUID(talk))
            pet = session.get(Pet, UUID(member.pet_id))
            user = session.get(User, pet.user_id)
            message = Message(
                role="user",
                input_source="text",
                conversation_id=conversation.id,
                content=text,
            )
            session.add(message)
            session.flush()
            cards = medicate(
                session,
                user=user,
                pet=pet,
                message=message,
                today=today,
                now=moment(hour),
            )

            assert bool(cards) == expected

    def tick(now):
        with Session(engine) as session, session.begin():
            deliver(session, now)

    def inbox():
        return member.get(PATH).json()

    def snapshot():
        with Session(engine) as session:
            query = select(Schedule).filter_by(pet_id=UUID(member.pet_id))
            rows = session.scalars(query).all()
            return [
                (
                    s.id,
                    s.rrule,
                    s.start_time,
                    s.starts_on,
                    s.generated_until,
                    s.updated_at,
                    [
                        (o.id, o.start_time, o.status, o.remind_at, o.updated_at)
                        for o in session.scalars(
                            select(ScheduleOccurrence)
                            .filter_by(schedule_id=s.id)
                            .order_by(ScheduleOccurrence.id)
                        )
                    ],
                )
                for s in rows
            ]

    def unchanged(expected):
        before = snapshot()
        assert len(before) == expected
        for text in NO_CHANGE:
            say(text, 5, False)
        assert snapshot() == before

    unchanged(0)
    say("초코랑 오늘 병원가서 약 타왔다.", 4)
    unchanged(1)
    say("초코 약 먹어야 돼", 5)
    assert "06:00" in inbox()["next_remind_at"]
    say("약 먹을 시간을 오후 7시 30분으로 등록해줘", 5)
    say("초코 약 먹어야 돼", 5)
    assert "19:30" in inbox()["next_remind_at"]
    tick(moment(6))
    assert not inbox()["items"]
    tick(moment(20))
    tick(moment(21))
    (row,) = inbox()["items"]
    path = PATH + "/" + row["id"]
    assert browser().get("/api/v1" + PATH).status_code == 401
    assert other.get(PATH).json()["items"] == []
    assert other.send("PATCH", path + "/read").status_code == 404
    assert other.send("DELETE", path).status_code == 404
    assert member.client.delete("/api/v1" + path).status_code == 403
    assert member.send("PATCH", path + "/read").status_code == 204
    assert inbox()["items"][0]["read_at"]
    assert member.send("DELETE", path).status_code == 204
    say("약 알림을 밤 11시로 변경해줘", 21)
    tick(moment(23))
    assert not inbox()["items"]
    assert str(today + DAY) in inbox()["next_remind_at"]
    say("약 알림 꺼줘", 22)
    say("초코 약 먹어야 돼", 22)
    assert inbox()["next_remind_at"] is None
    say("약 알림 켜줘", 22)
    tick(moment(23) + DAY)
    assert len(inbox()["items"]) == 1
    with Session(engine) as session:
        schedule = session.scalars(
            select(Schedule).filter_by(pet_id=UUID(member.pet_id))
        ).one()
        assert schedule.start_time == time(23)
        assert (
            session.scalars(
                select(ScheduleOccurrence)
                .filter_by(schedule_id=schedule.id)
                .where(ScheduleOccurrence.remind_at.is_not(None))
            )
            .one()
            .occurs_on
            == today + 2 * DAY
        )


@pytest.mark.parametrize(
    "text", ["약을 타왔어", "오늘 약 받아왔어", "오늘부터 약 먹어야 돼"]
)
def test_ask_subject(text):
    assert intent(text, "초코") == ("who", None)


def test_other_food_cannot_disable_medication():
    assert intent("초코가 마늘 다 먹었어. 약을 먹어야 돼", "초코") is None
    assert intent("초코 복약 중단해줘", "초코") == ("stop", None)
