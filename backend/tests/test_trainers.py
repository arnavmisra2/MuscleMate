def create_trainer(ctx, email="coach@example.com", name="Cory Coach", password="CoachPass123"):
    response = ctx.client.post(
        "/owner/trainers",
        json={"name": name, "email": email, "password": password},
        headers=ctx.owner,
    )
    return response


def login(ctx, email, password="Test@1234"):
    response = ctx.client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_trainer_routes_are_role_protected(ctx):
    assert ctx.client.get("/owner/trainers").status_code == 401
    assert ctx.client.get("/owner/trainers", headers=ctx.asha).status_code == 403
    assert ctx.client.get("/client/trainer").status_code == 401
    assert ctx.client.get("/client/trainer", headers=ctx.owner).status_code == 403
    assert ctx.client.get("/trainer/clients").status_code == 401
    assert ctx.client.get("/trainer/clients", headers=ctx.asha).status_code == 403


def test_owner_creates_login_ready_trainer_account(ctx):
    created = create_trainer(ctx)
    assert created.status_code == 201, created.text
    assert created.json()["role"] == "trainer"
    assert created.json()["email"] == "coach@example.com"

    trainer = login(ctx, "coach@example.com", "CoachPass123")
    assert ctx.client.get("/auth/me", headers=trainer).json()["role"] == "trainer"
    assert create_trainer(ctx, email="COACH@example.com").status_code == 400
    assert create_trainer(ctx, email="badpass@example.com", password="tiny").status_code == 422


def test_member_can_choose_change_and_remove_trainer(ctx):
    created = create_trainer(ctx)
    assert created.status_code == 201, created.text

    options = ctx.client.get("/client/trainer", headers=ctx.asha).json()
    assert options["current"] is None
    assert {trainer["email"] for trainer in options["trainers"]} == {"trainer@example.com", "coach@example.com"}

    selected = ctx.client.put(
        "/client/trainer",
        json={"trainer_id": created.json()["id"]},
        headers=ctx.asha,
    )
    assert selected.status_code == 200
    assert selected.json()["current"]["email"] == "coach@example.com"

    changed = ctx.client.put(
        "/client/trainer",
        json={"trainer_id": ctx.ids["trainer"]},
        headers=ctx.asha,
    )
    assert changed.status_code == 200
    assert changed.json()["current"]["email"] == "trainer@example.com"
    owner_list = ctx.client.get("/owner/trainers", headers=ctx.owner).json()["items"]
    assert next(row for row in owner_list if row["email"] == "trainer@example.com")["client_count"] == 1

    removed = ctx.client.delete("/client/trainer", headers=ctx.asha)
    assert removed.status_code == 200
    assert removed.json()["current"] is None
    owner_list = ctx.client.get("/owner/trainers", headers=ctx.owner).json()["items"]
    assert next(row for row in owner_list if row["email"] == "trainer@example.com")["client_count"] == 0
    assert ctx.client.put("/client/trainer", json={"trainer_id": ctx.ids["asha"]}, headers=ctx.asha).status_code == 404


def test_trainers_only_see_members_who_selected_them(ctx):
    plan = ctx.client.post(
        "/owner/plans",
        json={"name": "Coach Plan", "duration_days": 30, "price": 900},
        headers=ctx.owner,
    )
    assert plan.status_code == 201
    membership = ctx.client.post(
        f"/owner/members/{ctx.ids['asha']}/memberships",
        json={"plan_id": plan.json()["id"]},
        headers=ctx.owner,
    )
    assert membership.status_code == 201
    selected = ctx.client.put(
        "/client/trainer",
        json={"trainer_id": ctx.ids["trainer"]},
        headers=ctx.asha,
    )
    assert selected.status_code == 200

    trainer_page = ctx.client.get("/trainer/clients", headers=ctx.trainer)
    assert trainer_page.status_code == 200
    assert trainer_page.json()["client_count"] == 1
    assert trainer_page.json()["clients"][0]["name"] == "Asha Verma"
    assert trainer_page.json()["active_memberships"] == 1
    assert trainer_page.json()["clients"][0]["membership_status"] == "active"
    assert trainer_page.json()["clients"][0]["plan_name"] == "Coach Plan"

    created = create_trainer(ctx, email="othercoach@example.com", name="Omar Coach")
    assert created.status_code == 201
    other_trainer = login(ctx, "othercoach@example.com", "CoachPass123")
    assert ctx.client.get("/trainer/clients", headers=other_trainer).json()["client_count"] == 0
