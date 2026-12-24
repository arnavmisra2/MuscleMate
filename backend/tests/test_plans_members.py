from datetime import date, timedelta

from app.core import clock

TODAY = date(2026, 12, 23)  # must match tests/conftest.py


def make_plan(ctx, name="Monthly", days=30, price=999, **extra):
    res = ctx.client.post("/owner/plans", json={"name": name, "duration_days": days, "price": price, **extra}, headers=ctx.owner)
    assert res.status_code == 201, res.text
    return res.json()


def assign(ctx, member, plan):
    return ctx.client.post(f"/owner/members/{ctx.ids[member]}/memberships", json={"plan_id": plan["id"]}, headers=ctx.owner)


# ---------- who is allowed in ----------
def test_plans_and_members_need_the_owner_role(ctx):
    for url in ("/owner/plans", "/owner/members"):
        assert ctx.client.get(url).status_code == 401
        assert ctx.client.get(url, headers=ctx.asha).status_code == 403
        assert ctx.client.get(url, headers=ctx.trainer).status_code == 403
    assert ctx.client.post("/owner/plans", json={"name": "X1", "duration_days": 5, "price": 1}, headers=ctx.asha).status_code == 403


# ---------- plans ----------
def test_create_and_list_plans(ctx):
    make_plan(ctx, "Yearly", 365, 9999)
    make_plan(ctx, "Monthly", 30, 999)
    names = [p["name"] for p in ctx.client.get("/owner/plans", headers=ctx.owner).json()]
    assert names == ["Monthly", "Yearly"]  # cheapest first


def test_plan_name_must_be_unique_ignoring_case(ctx):
    make_plan(ctx, "Monthly")
    res = ctx.client.post("/owner/plans", json={"name": "  monthly ", "duration_days": 30, "price": 5}, headers=ctx.owner)
    assert res.status_code == 400


def test_plan_validation(ctx):
    bad = [
        {"name": "A", "duration_days": 30, "price": 10},
        {"name": "Okay", "duration_days": 0, "price": 10},
        {"name": "Okay", "duration_days": 30, "price": -1},
        {"name": "Okay", "duration_days": 5000, "price": 10},
    ]
    for body in bad:
        assert ctx.client.post("/owner/plans", json=body, headers=ctx.owner).status_code == 422


def test_edit_and_deactivate_plan(ctx):
    plan = make_plan(ctx)
    res = ctx.client.patch(f"/owner/plans/{plan['id']}", json={"price": 1099, "is_active": False}, headers=ctx.owner)
    assert res.status_code == 200 and res.json()["price"] == 1099 and res.json()["is_active"] is False
    active_only = ctx.client.get("/owner/plans?include_inactive=false", headers=ctx.owner).json()
    assert active_only == []
    assert ctx.client.patch("/owner/plans/999", json={"price": 1}, headers=ctx.owner).status_code == 404
    assert ctx.client.patch(f"/owner/plans/{plan['id']}", json={"price": None}, headers=ctx.owner).status_code == 422


# ---------- assigning plans ----------
def test_assign_plan_dates(ctx):
    plan = make_plan(ctx, days=30)
    res = assign(ctx, "asha", plan)
    assert res.status_code == 201
    m = res.json()
    assert m["start_date"] == TODAY.isoformat()
    assert m["end_date"] == (TODAY + timedelta(days=29)).isoformat()  # 30 days, both ends counted
    assert m["status"] == "active"


def test_second_plan_starts_after_the_first_ends(ctx):
    monthly = make_plan(ctx, "Monthly", 30, 999)
    first = assign(ctx, "asha", monthly).json()
    second = assign(ctx, "asha", monthly).json()
    assert second["start_date"] == (date.fromisoformat(first["end_date"]) + timedelta(days=1)).isoformat()
    assert second["status"] == "upcoming"
    detail = ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()
    assert detail["status"] == "active"
    assert [x["status"] for x in detail["memberships"]] == ["upcoming", "active"]  # newest first


def test_inactive_plan_cannot_be_assigned(ctx):
    plan = make_plan(ctx)
    ctx.client.patch(f"/owner/plans/{plan['id']}", json={"is_active": False}, headers=ctx.owner)
    assert assign(ctx, "asha", plan).status_code == 400


def test_only_clients_can_hold_memberships(ctx):
    plan = make_plan(ctx)
    assert assign(ctx, "trainer", plan).status_code == 404
    assert assign(ctx, "owner", plan).status_code == 404
    res = ctx.client.post("/owner/members/999/memberships", json={"plan_id": plan["id"]}, headers=ctx.owner)
    assert res.status_code == 404
    res = ctx.client.post(f"/owner/members/{ctx.ids['asha']}/memberships", json={"plan_id": 999}, headers=ctx.owner)
    assert res.status_code == 404


def test_editing_a_plan_does_not_rewrite_history(ctx):
    plan = make_plan(ctx, "Monthly", 30, 999)
    assign(ctx, "asha", plan)
    ctx.client.patch(f"/owner/plans/{plan['id']}", json={"name": "Monthly Plus", "price": 1500}, headers=ctx.owner)
    m = ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()["memberships"][0]
    assert m["plan_name"] == "Monthly" and m["price"] == 999


# ---------- cancelling ----------
def test_cancel_membership(ctx):
    plan = make_plan(ctx)
    m = assign(ctx, "asha", plan).json()
    url = f"/owner/members/{ctx.ids['asha']}/memberships/{m['id']}/cancel"
    res = ctx.client.post(url, headers=ctx.owner)
    assert res.status_code == 200 and res.json()["status"] == "cancelled"
    assert ctx.client.post(url, headers=ctx.owner).status_code == 400  # already cancelled
    detail = ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()
    assert detail["status"] == "none"


def test_cannot_cancel_someone_elses_membership(ctx):
    m = assign(ctx, "asha", make_plan(ctx)).json()
    url = f"/owner/members/{ctx.ids['rohan']}/memberships/{m['id']}/cancel"
    assert ctx.client.post(url, headers=ctx.owner).status_code == 404


# ---------- status over time ----------
def test_membership_expires_after_its_last_day(ctx, monkeypatch):
    assign(ctx, "asha", make_plan(ctx, days=30))
    last_day = TODAY + timedelta(days=29)

    monkeypatch.setattr(clock, "gym_today", lambda: last_day)
    assert ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()["status"] == "active"

    monkeypatch.setattr(clock, "gym_today", lambda: last_day + timedelta(days=1))
    assert ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()["status"] == "expired"


def test_renewal_after_expiry_starts_today(ctx, monkeypatch):
    plan = make_plan(ctx, days=30)
    assign(ctx, "asha", plan)
    later = TODAY + timedelta(days=60)
    monkeypatch.setattr(clock, "gym_today", lambda: later)
    renewed = assign(ctx, "asha", plan).json()
    assert renewed["start_date"] == later.isoformat() and renewed["status"] == "active"


# ---------- member list ----------
def test_member_list_search_filter_and_paging(ctx):
    plan = make_plan(ctx)
    assign(ctx, "asha", plan)

    everyone = ctx.client.get("/owner/members", headers=ctx.owner).json()
    assert everyone["total"] == 3
    assert [r["name"] for r in everyone["items"]] == ["Asha Verma", "Meera Iyer", "Rohan Mehta"]
    assert "owner@example.com" not in str(everyone) and "trainer@example.com" not in str(everyone)

    assert ctx.client.get("/owner/members?q=rohan", headers=ctx.owner).json()["total"] == 1
    assert ctx.client.get("/owner/members?q=%25", headers=ctx.owner).json()["total"] == 0  # '%' is not a wildcard

    active = ctx.client.get("/owner/members?status=active", headers=ctx.owner).json()
    assert [r["name"] for r in active["items"]] == ["Asha Verma"]
    assert active["items"][0]["plan_name"] == "Monthly"
    assert ctx.client.get("/owner/members?status=none", headers=ctx.owner).json()["total"] == 2
    assert ctx.client.get("/owner/members?status=bogus", headers=ctx.owner).status_code == 422

    page = ctx.client.get("/owner/members?limit=2&offset=2", headers=ctx.owner).json()
    assert page["total"] == 3 and len(page["items"]) == 1


# ---------- dashboard number ----------
def test_summary_counts_members_with_an_active_plan_once(ctx):
    plan = make_plan(ctx)
    assign(ctx, "asha", plan)
    assign(ctx, "asha", plan)  # a second, upcoming plan must not count her twice
    assign(ctx, "rohan", plan)
    data = ctx.client.get("/owner/summary", headers=ctx.owner).json()
    assert data["active_memberships"] == 2
    assert data["clients"] == 3
