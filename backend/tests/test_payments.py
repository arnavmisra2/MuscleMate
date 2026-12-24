from datetime import timedelta

from app.core import clock


def make_membership(ctx, price=999):
    plan = ctx.client.post(
        "/owner/plans",
        json={"name": "Monthly", "duration_days": 30, "price": price},
        headers=ctx.owner,
    )
    assert plan.status_code == 201, plan.text
    assigned = ctx.client.post(
        f"/owner/members/{ctx.ids['asha']}/memberships",
        json={"plan_id": plan.json()["id"]},
        headers=ctx.owner,
    )
    assert assigned.status_code == 201, assigned.text
    return assigned.json()


def record(ctx, membership_id, amount, **values):
    body = {
        "membership_id": membership_id,
        "amount": amount,
        "method": "cash",
        "paid_on": clock.gym_today().isoformat(),
        **values,
    }
    return ctx.client.post("/owner/payments", json=body, headers=ctx.owner)


def test_payments_are_owner_only(ctx):
    assert ctx.client.get("/owner/payments").status_code == 401
    assert ctx.client.get("/owner/payments", headers=ctx.asha).status_code == 403
    assert ctx.client.get("/owner/payments", headers=ctx.trainer).status_code == 403
    assert ctx.client.get("/owner/payments/due", headers=ctx.asha).status_code == 403


def test_partial_payments_update_membership_balance_and_revenue(ctx):
    membership = make_membership(ctx)
    before = ctx.client.get("/owner/payments/due", headers=ctx.owner).json()
    assert before["items"][0]["due_amount"] == 999

    first = record(ctx, membership["id"], 400, method="upi", note="First part")
    assert first.status_code == 201, first.text
    assert first.json()["method"] == "upi" and first.json()["note"] == "First part"

    detail = ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()
    assert detail["memberships"][0]["payment_status"] == "unpaid"
    assert detail["memberships"][0]["paid_amount"] == 400
    assert detail["memberships"][0]["due_amount"] == 599

    row = ctx.client.get("/owner/members?status=active", headers=ctx.owner).json()["items"][0]
    assert row["payment_status"] == "unpaid" and row["due_amount"] == 599

    second = record(ctx, membership["id"], 599, method="card")
    assert second.status_code == 201, second.text
    detail = ctx.client.get(f"/owner/members/{ctx.ids['asha']}", headers=ctx.owner).json()
    assert detail["memberships"][0]["payment_status"] == "paid"
    assert detail["memberships"][0]["paid_amount"] == 999
    assert detail["memberships"][0]["due_amount"] == 0
    assert ctx.client.get("/owner/payments/due", headers=ctx.owner).json()["items"] == []

    month = clock.gym_today().strftime("%Y-%m")
    payments = ctx.client.get(f"/owner/payments?month={month}", headers=ctx.owner).json()
    assert payments["month_total"] == 999
    assert payments["total_count"] == 2
    assert ctx.client.get("/owner/summary", headers=ctx.owner).json()["revenue_this_month"] == 999


def test_payment_rejects_overpayment_unknown_membership_and_future_date(ctx):
    membership = make_membership(ctx)
    assert record(ctx, membership["id"], 1000).status_code == 400
    assert record(ctx, 999, 1).status_code == 404
    tomorrow = (clock.gym_today() + timedelta(days=1)).isoformat()
    assert record(ctx, membership["id"], 1, paid_on=tomorrow).status_code == 400
    assert record(ctx, membership["id"], 1, method="bitcoin").status_code == 422


def test_payment_month_filter_and_validation(ctx):
    membership = make_membership(ctx)
    record(ctx, membership["id"], 300)

    previous_month = ctx.client.get("/owner/payments?month=2026-11", headers=ctx.owner).json()
    assert previous_month["month_total"] == 0
    assert previous_month["items"] == []
    assert ctx.client.get("/owner/payments?month=2026-13", headers=ctx.owner).status_code == 422
