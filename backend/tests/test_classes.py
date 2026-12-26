from datetime import datetime

from app.core import clock


def create_membership(ctx, member_key, days=30):
    plan = ctx.client.post(
        "/owner/plans",
        json={"name": "Class Access " + member_key.title(), "duration_days": days, "price": 999},
        headers=ctx.owner,
    )
    assert plan.status_code == 201, plan.text
    membership = ctx.client.post(
        f"/owner/members/{ctx.ids[member_key]}/memberships",
        json={"plan_id": plan.json()["id"]},
        headers=ctx.owner,
    )
    assert membership.status_code == 201, membership.text


def create_class(ctx, title="Strength Circuit", capacity=1, starts_at="2026-12-24T09:00:00", trainer_id=None):
    response = ctx.client.post(
        "/owner/classes",
        json={
            "title": title,
            "description": "Coach-led full-body session",
            "starts_at": starts_at,
            "duration_minutes": 60,
            "capacity": capacity,
            "location": "Main studio",
            "trainer_id": trainer_id,
        },
        headers=ctx.owner,
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(ctx, email):
    response = ctx.client.post("/auth/login", data={"username": email, "password": "Test@1234"})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_classes_are_separated_by_role(ctx):
    assert ctx.client.get("/owner/classes").status_code == 401
    assert ctx.client.get("/owner/classes", headers=ctx.asha).status_code == 403
    assert ctx.client.get("/client/classes").status_code == 401
    assert ctx.client.get("/client/classes", headers=ctx.owner).status_code == 403
    assert ctx.client.post("/client/classes/1/booking", headers=ctx.trainer).status_code == 403


def test_owner_can_schedule_future_classes_and_invalid_times_are_rejected(ctx, monkeypatch):
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 23, 8, 0))
    scheduled = create_class(ctx)
    assert scheduled["title"] == "Strength Circuit"
    assert scheduled["booked_count"] == 0
    assert scheduled["status"] == "scheduled"

    past = ctx.client.post(
        "/owner/classes",
        json={
            "title": "Old session",
            "starts_at": "2026-12-22T09:00:00",
            "duration_minutes": 60,
            "capacity": 10,
            "location": "Main studio",
        },
        headers=ctx.owner,
    )
    assert past.status_code == 400

    invalid_capacity = ctx.client.post(
        "/owner/classes",
        json={
            "title": "Invalid capacity",
            "starts_at": "2026-12-25T09:00:00",
            "duration_minutes": 60,
            "capacity": 0,
            "location": "Main studio",
        },
        headers=ctx.owner,
    )
    assert invalid_capacity.status_code == 422


def test_owner_can_assign_or_clear_a_class_trainer(ctx, monkeypatch):
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 23, 8, 0))
    gym_class = create_class(ctx)
    assigned = ctx.client.patch(
        f"/owner/classes/{gym_class['id']}/trainer",
        json={"trainer_id": ctx.ids["trainer"]},
        headers=ctx.owner,
    )
    assert assigned.status_code == 200
    assert assigned.json()["trainer_id"] == ctx.ids["trainer"]
    assert assigned.json()["trainer_name"] == "Tara Trainer"

    cleared = ctx.client.patch(
        f"/owner/classes/{gym_class['id']}/trainer",
        json={"trainer_id": None},
        headers=ctx.owner,
    )
    assert cleared.status_code == 200
    assert cleared.json()["trainer_id"] is None
    assert cleared.json()["trainer_name"] is None
    assert ctx.client.patch(
        "/owner/classes/999/trainer", json={"trainer_id": ctx.ids["trainer"]}, headers=ctx.owner
    ).status_code == 404
    assert ctx.client.patch(
        f"/owner/classes/{gym_class['id']}/trainer", json={"trainer_id": 999}, headers=ctx.owner
    ).status_code == 404


def test_trainer_sees_only_assigned_class_rosters(ctx, monkeypatch):
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 23, 8, 0))
    assigned = create_class(ctx, trainer_id=ctx.ids["trainer"])
    unassigned = create_class(ctx, title="Open session")

    classes = ctx.client.get("/trainer/classes", headers=ctx.trainer)
    assert classes.status_code == 200
    assert [item["id"] for item in classes.json()["items"]] == [assigned["id"]]
    assert classes.json()["items"][0]["trainer_name"] == "Tara Trainer"
    assert ctx.client.get(f"/trainer/classes/{assigned['id']}", headers=ctx.trainer).status_code == 200
    assert ctx.client.get(f"/trainer/classes/{unassigned['id']}", headers=ctx.trainer).status_code == 404
    assert ctx.client.get("/trainer/classes", headers=ctx.asha).status_code == 403
    assert ctx.client.get("/trainer/classes", headers=ctx.owner).status_code == 403

    other = ctx.client.post("/owner/trainers", json={
        "name": "Other Trainer", "email": "other-trainer@example.com", "password": "StrongPass123",
    }, headers=ctx.owner)
    assert other.status_code == 201
    other_login = ctx.client.post(
        "/auth/login", data={"username": "other-trainer@example.com", "password": "StrongPass123"}
    )
    assert other_login.status_code == 200
    other_headers = {"Authorization": "Bearer " + other_login.json()["access_token"]}
    assert ctx.client.get("/trainer/classes", headers=other_headers).json()["items"] == []
    assert ctx.client.get(f"/trainer/classes/{assigned['id']}", headers=other_headers).status_code == 404


def test_full_class_waitlists_and_promotes_the_next_member_on_cancellation(ctx, monkeypatch):
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 23, 8, 0))
    create_membership(ctx, "asha")
    create_membership(ctx, "rohan")
    gym_class = create_class(ctx, capacity=1)

    booked = ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha)
    assert booked.status_code == 201, booked.text
    assert booked.json()["booking_status"] == "booked"

    rohan = login(ctx, "rohan@example.com")
    waiting = ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=rohan)
    assert waiting.status_code == 201, waiting.text
    assert waiting.json()["booking_status"] == "waitlisted"
    assert waiting.json()["waitlist_position"] == 1
    assert ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=rohan).status_code == 409

    roster = ctx.client.get(f"/owner/classes/{gym_class['id']}", headers=ctx.owner).json()
    assert roster["gym_class"]["booked_count"] == 1
    assert roster["gym_class"]["waitlist_count"] == 1
    assert [member["status"] for member in roster["members"]] == ["booked", "waitlisted"]

    cancelled = ctx.client.delete(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha)
    assert cancelled.status_code == 200
    assert cancelled.json()["promoted_member_name"] == "Rohan Mehta"

    rohan_classes = ctx.client.get("/client/classes", headers=rohan).json()["items"]
    assert rohan_classes[0]["booking_status"] == "booked"
    assert rohan_classes[0]["waitlist_count"] == 0
    assert ctx.client.delete(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha).status_code == 404


def test_membership_is_required_and_owner_cancellation_clears_bookings(ctx, monkeypatch):
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 23, 8, 0))
    gym_class = create_class(ctx)
    no_membership = ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha)
    assert no_membership.status_code == 403

    create_membership(ctx, "asha")
    assert ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha).status_code == 201
    cancelled = ctx.client.post(f"/owner/classes/{gym_class['id']}/cancel", headers=ctx.owner)
    assert cancelled.status_code == 200
    assert "bookings" in cancelled.json()["message"]
    assert ctx.client.get("/client/classes", headers=ctx.asha).json()["items"] == []
    assert ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha).status_code == 400


def test_member_cannot_book_a_class_after_it_starts(ctx, monkeypatch):
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 23, 8, 0))
    create_membership(ctx, "asha")
    gym_class = create_class(ctx, starts_at="2026-12-24T09:00:00")
    monkeypatch.setattr(clock, "gym_now", lambda: datetime(2026, 12, 24, 9, 0))
    response = ctx.client.post(f"/client/classes/{gym_class['id']}/booking", headers=ctx.asha)
    assert response.status_code == 400
