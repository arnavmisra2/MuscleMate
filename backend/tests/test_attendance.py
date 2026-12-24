from datetime import date, datetime, timedelta, timezone

import jwt

from app.core import clock
from app.core.config import settings
from app.core.security import create_checkin_token


def make_member(ctx, member_key="asha", duration_days=30):
    plan = ctx.client.post(
        "/owner/plans",
        json={"name": "Attendance Plan", "duration_days": duration_days, "price": 999},
        headers=ctx.owner,
    )
    assert plan.status_code == 201, plan.text
    membership = ctx.client.post(
        f"/owner/members/{ctx.ids[member_key]}/memberships",
        json={"plan_id": plan.json()["id"]},
        headers=ctx.owner,
    )
    assert membership.status_code == 201, membership.text
    return membership.json()


def check_in(ctx, member_id, token=None):
    if token is None:
        token = create_checkin_token(member_id)[0]
    return ctx.client.post(
        "/owner/attendance/check-in",
        json={"token": token},
        headers=ctx.owner,
    )


def test_attendance_routes_require_owner_and_qr_is_client_only(ctx):
    assert ctx.client.get("/owner/attendance").status_code == 401
    assert ctx.client.get("/owner/attendance", headers=ctx.asha).status_code == 403
    assert ctx.client.post("/owner/attendance/check-in", json={"token": "x"}, headers=ctx.trainer).status_code == 403
    assert ctx.client.get("/client/qr").status_code == 401
    assert ctx.client.get("/client/qr", headers=ctx.owner).status_code == 403


def test_active_member_scan_creates_one_attendance_and_updates_summary(ctx):
    membership = make_member(ctx)
    qr_response = ctx.client.get("/client/qr", headers=ctx.asha)
    assert qr_response.status_code == 200, qr_response.text
    qr_data = qr_response.json()
    assert qr_data["token"]
    assert "<svg" in qr_data["svg"]
    assert "<path" in qr_data["svg"]

    response = check_in(ctx, ctx.ids["asha"], qr_data["token"])

    assert response.status_code == 201, response.text
    item = response.json()
    assert item["member_name"] == "Asha Verma"
    assert item["membership_id"] == membership["id"]
    assert item["plan_name"] == "Attendance Plan"
    assert item["checked_in_on"] == clock.gym_today().isoformat()

    page = ctx.client.get("/owner/attendance", headers=ctx.owner)
    assert page.status_code == 200
    assert page.json()["total"] == 1
    assert page.json()["items"][0]["member_id"] == ctx.ids["asha"]
    assert ctx.client.get("/owner/summary", headers=ctx.owner).json()["check_ins_today"] == 1

    duplicate = check_in(ctx, ctx.ids["asha"])
    assert duplicate.status_code == 409
    assert ctx.client.get("/owner/attendance", headers=ctx.owner).json()["total"] == 1


def test_expired_or_missing_membership_refuses_check_in(ctx, monkeypatch):
    make_member(ctx, duration_days=1)
    token = create_checkin_token(ctx.ids["asha"])[0]
    monkeypatch.setattr(clock, "gym_today", lambda: date(2026, 12, 24))
    expired = check_in(ctx, ctx.ids["asha"], token)
    assert expired.status_code == 403
    assert "expired" in expired.json()["detail"].lower()

    no_membership = check_in(ctx, ctx.ids["meera"])
    assert no_membership.status_code == 403
    assert "active membership" in no_membership.json()["detail"].lower()


def test_check_in_rejects_invalid_or_expired_qr_token(ctx):
    invalid = check_in(ctx, ctx.ids["asha"], "not-a-signed-token")
    assert invalid.status_code == 401

    expired_token = jwt.encode(
        {
            "sub": str(ctx.ids["asha"]),
            "role": "client",
            "purpose": "gym_checkin",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    assert check_in(ctx, ctx.ids["asha"], expired_token).status_code == 401

    non_client_token = create_checkin_token(ctx.ids["owner"])[0]
    assert check_in(ctx, ctx.ids["asha"], non_client_token).status_code == 401


def test_member_month_calendar_only_returns_the_signed_in_members_days(ctx):
    make_member(ctx)
    assert check_in(ctx, ctx.ids["asha"]).status_code == 201

    month = ctx.client.get("/client/attendance", headers=ctx.asha)
    assert month.status_code == 200
    assert month.json() == {
        "month": "2026-12",
        "total_checkins": 1,
        "attended_days": ["2026-12-23"],
    }

    rohan_login = ctx.client.post("/auth/login", data={"username": "rohan@example.com", "password": "Test@1234"})
    rohan = {"Authorization": "Bearer " + rohan_login.json()["access_token"]}
    other_member = ctx.client.get("/client/attendance?year=2026&month=12", headers=rohan)
    assert other_member.status_code == 200
    assert other_member.json()["attended_days"] == []

    assert ctx.client.get("/client/attendance").status_code == 401
    assert ctx.client.get("/client/attendance", headers=ctx.owner).status_code == 403
    assert ctx.client.get("/client/attendance?year=2026", headers=ctx.asha).status_code == 422
    assert ctx.client.get("/client/attendance?year=2026&month=13", headers=ctx.asha).status_code == 422
