from app.core import clock


def make_plan(ctx, name, days=30, price=999):
    response = ctx.client.post(
        "/owner/plans",
        json={"name": name, "duration_days": days, "price": price},
        headers=ctx.owner,
    )
    assert response.status_code == 201, response.text
    return response.json()


def assign(ctx, member_key, plan):
    response = ctx.client.post(
        f"/owner/members/{ctx.ids[member_key]}/memberships",
        json={"plan_id": plan["id"]},
        headers=ctx.owner,
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(ctx, email):
    response = ctx.client.post("/auth/login", data={"username": email, "password": "Test@1234"})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_client_membership_endpoint_is_client_only(ctx):
    assert ctx.client.get("/client/membership").status_code == 401
    assert ctx.client.get("/client/membership", headers=ctx.owner).status_code == 403
    assert ctx.client.get("/client/membership", headers=ctx.trainer).status_code == 403


def test_client_sees_only_their_membership_history(ctx):
    asha_plan = make_plan(ctx, "Asha Strength", price=999)
    rohan_plan = make_plan(ctx, "Rohan Conditioning", price=1500)
    active = assign(ctx, "asha", asha_plan)
    upcoming = assign(ctx, "asha", asha_plan)
    assign(ctx, "rohan", rohan_plan)

    data = ctx.client.get("/client/membership", headers=ctx.asha).json()

    assert data["today"] == clock.gym_today().isoformat()
    assert data["current"]["id"] == active["id"]
    assert data["current"]["status"] == "active"
    assert data["current"]["days_remaining"] == 30
    assert [item["id"] for item in data["memberships"]] == [upcoming["id"], active["id"]]
    assert [item["status"] for item in data["memberships"]] == ["upcoming", "active"]
    assert "payments" not in data
    assert "Rohan Conditioning" not in str(data)


def test_client_without_membership_gets_an_empty_state(ctx):
    response = ctx.client.get("/client/membership", headers=login(ctx, "meera@example.com"))

    assert response.status_code == 200
    assert response.json()["current"] is None
    assert response.json()["memberships"] == []
