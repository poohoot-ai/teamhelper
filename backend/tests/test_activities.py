"""활동 목록·상세·수정·삭제 테스트 (API-028~031)."""

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.clock import today_kst
from tests.conftest import Member


def _path(member: Member, activity_id: str = "") -> str:
    return f"/pets/{member.pet_id}/activities" + (f"/{activity_id}" if activity_id else "")


def _say(member: Member, text: str = "산책했어") -> dict[str, Any]:
    """챗봇으로 활동을 남기고 방금 저장한 활동을 준다."""
    member.say(member.talk(), text)
    return max(member.get(_path(member)).json()["items"], key=lambda row: row["posted_at"])


def _counts(member: Member, day: str) -> dict[str, int] | None:
    """그 주의 활동 수. 활동이 없는 주는 None이다."""
    return member.get(f"/pets/{member.pet_id}/stats", period="week", date=day).json()["counts"]


def test_list_is_newest_first_with_pages_and_filters(member: Member):
    for text in ("산책했어", "어제 병원 다녀왔어", "미용했어"):
        member.say(member.talk(), text)
    first = member.get(_path(member), limit=2).json()
    second = member.get(_path(member), limit=2, cursor=first["next_cursor"]).json()
    kinds = [row["activity_type"] for row in first["items"] + second["items"]]
    assert kinds == ["grooming", "walk", "vet"]
    assert second["next_cursor"] is None

    vets = member.get(_path(member), activity_type="vet").json()["items"]
    assert [row["activity_type"] for row in vets] == ["vet"]
    today = today_kst().isoformat()
    assert len(member.get(_path(member), date_from=today).json()["items"]) == 2
    yesterday = (today_kst() - timedelta(days=1)).isoformat()
    assert len(member.get(_path(member), date_to=yesterday).json()["items"]) == 1
    assert member.get(_path(member), activity_type="swim").status_code == 400
    assert member.get(_path(member), date_from=today, date_to=yesterday).status_code == 400


def test_edit_changes_only_sent_fields(member: Member):
    before = _say(member)
    path = _path(member, before["id"])
    body = {"title": " 저녁 산책 ", "time_of_day": "evening", "occurred_time": "19:30"}
    edited = member.send("PATCH", path, json=body)
    assert edited.status_code == 200
    # 날짜를 안 바꿨으므로 날짜 출처는 그대로이다.
    assert edited.json() == before | body | {"title": "저녁 산책"}
    assert member.get(path).json() == edited.json()

    cleared = member.send("PATCH", path, json={"time_of_day": None, "occurred_time": None})
    assert cleared.json() == before | {"title": "저녁 산책"}
    assert member.send("PATCH", path, json={"description": "첫눈"}).json()["description"] == "첫눈"
    assert member.send("PATCH", path, json={"description": " "}).json()["description"] is None


def test_edit_date_moves_stats_but_not_post(member: Member):
    before = _say(member)
    assert before["date_source"] == "posting_default"
    post = member.get(f"/pets/{member.pet_id}/feed").json()["items"][0]
    today, old = today_kst(), today_kst() - timedelta(days=14)
    body = {"occurred_on": old.isoformat()}
    edited = member.send("PATCH", _path(member, before["id"]), json=body).json()
    assert (edited["occurred_on"], edited["date_source"]) == (old.isoformat(), "user")
    assert edited["feed_posts"] == before["feed_posts"] != []

    assert _counts(member, today.isoformat()) is None
    assert _counts(member, old.isoformat())["walk"] == 1
    same = member.get(f"/pets/{member.pet_id}/feed").json()["items"][0]
    assert (same["content"], same["activity_date"]) == (post["content"], post["activity_date"])


def test_edit_type_moves_stats(member: Member):
    activity = _say(member)
    member.send("PATCH", _path(member, activity["id"]), json={"activity_type": "grooming"})
    counts = _counts(member, today_kst().isoformat())
    assert (counts["walk"], counts["grooming"]) == (0, 1)


@pytest.mark.parametrize(
    "bad",
    [
        {"title": " "},
        {"title": None},
        {"title": "가" * 61},
        {"description": "가" * 2001},
        {"activity_type": "swim"},
        {"activity_type": None},
        {"occurred_on": None},
        {"occurred_on": "2999-01-01"},
        {"time_of_day": "night"},
        {"occurred_time": "25:00"},
        {"occurred_time": "19:30:10"},
        {"occurred_time": 1930},
    ],
)
def test_bad_edit_is_400(bad: dict[str, Any], member: Member):
    activity = _say(member)
    response = member.send("PATCH", _path(member, activity["id"]), json=bad)
    assert (response.status_code, response.json()["error"]["code"]) == (400, "validation_error")
    assert response.json()["error"]["details"][0]["field"] == next(iter(bad))
    assert member.get(_path(member, activity["id"])).json() == activity


def test_delete_keeps_post(member: Member):
    activity = _say(member)
    path = _path(member, activity["id"])
    assert member.send("DELETE", path).status_code == 204
    assert member.get(path).status_code == 404
    assert member.send("DELETE", path).status_code == 404
    post = member.get(f"/pets/{member.pet_id}/feed").json()["items"][0]
    assert (post["content"], post["activity"]) == ("산책했어", None)
    assert _counts(member, today_kst().isoformat()) is None


def test_delete_keeps_medical_visit(member: Member):
    body = {
        "visited_on": today_kst().isoformat(),
        "visit_type": "consultation",
        "summary": "정기 검진",
        "document_type": "other",
    }
    visits = f"/pets/{member.pet_id}/medical-visits"
    assert member.post(visits, body).status_code == 201
    visit = member.get(visits).json()["items"][0]
    assert member.send("DELETE", _path(member, visit["activity"]["id"])).status_code == 204
    assert member.get(visits).json()["items"] == [visit | {"activity": None}]


def test_only_owner_can_use(new_member: Callable[..., Member], browser: Callable[[], TestClient]):
    owner, other = new_member(), new_member()
    activity = _say(owner)
    path = _path(owner, activity["id"])
    assert other.get(_path(owner)).status_code == 404
    for method in ("GET", "PATCH", "DELETE"):
        # 남의 반려동물 주소로도, 자기 반려동물 주소에 남의 활동 ID를 넣어도 찾을 수 없다.
        assert other.send(method, path, json={}).status_code == 404
        assert other.send(method, _path(other, activity["id"]), json={}).status_code == 404
        assert browser().request(method, f"/api/v1{path}", json={}).status_code == 401
    for method in ("PATCH", "DELETE"):
        assert owner.client.request(method, f"/api/v1{path}", json={}).status_code == 403
    assert owner.get(path).json() == activity
