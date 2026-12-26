from datetime import date


def sample_plan(name="Four day strength split"):
    return {
        "name": name,
        "goal": "Build strength",
        "description": "A small plan created by a member.",
        "duration_days": 28,
        "days": [
            {
                "day_number": 1,
                "title": "Upper body",
                "focus": "Press and pull",
                "is_rest_day": False,
                "notes": "Warm up before your first set.",
                "exercises": [
                    {"exercise_name": "Bench press", "sets": 4, "reps": "6-8", "rest_seconds": 120},
                    {"exercise_name": "Row", "sets": 3, "reps": "8-10"},
                ],
            },
            {
                "day_number": 2,
                "title": "Recovery",
                "is_rest_day": True,
                "exercises": [],
            },
        ],
    }


def test_member_can_create_plan_preview_it_and_follow(ctx):
    created = ctx.client.post("/client/plans", headers=ctx.asha, json=sample_plan())
    assert created.status_code == 201
    plan = created.json()
    assert plan["name"] == "Four day strength split"
    assert plan["day_count"] == 2
    assert plan["exercise_count"] == 2
    assert plan["days"][0]["exercises"][0]["reps"] == "6-8"

    library = ctx.client.get("/client/plans", headers=ctx.asha).json()
    assert [item["id"] for item in library["items"]] == [plan["id"]]
    assert library["items"][0]["is_template"] is False

    followed = ctx.client.post(f"/client/plans/{plan['id']}/follow", headers=ctx.asha)
    assert followed.status_code == 200
    assert followed.json()["started_on"] == date(2026, 12, 23).isoformat()
    assert followed.json()["current_day"] == 1
    assert followed.json()["plan"]["id"] == plan["id"]
    assert ctx.client.get("/client/plans/following", headers=ctx.asha).json()["current_day"] == 1

    stopped = ctx.client.delete("/client/plans/following", headers=ctx.asha)
    assert stopped.status_code == 200
    assert ctx.client.get("/client/plans/following", headers=ctx.asha).json() is None


def test_member_plans_are_private_and_role_restricted(ctx):
    created = ctx.client.post("/client/plans", headers=ctx.asha, json=sample_plan())
    plan_id = created.json()["id"]
    rohan_login = ctx.client.post(
        "/auth/login", data={"username": "rohan@example.com", "password": "Test@1234"}
    )
    rohan = {"Authorization": "Bearer " + rohan_login.json()["access_token"]}

    assert ctx.client.get(f"/client/plans/{plan_id}", headers=rohan).status_code == 404
    assert ctx.client.post(f"/client/plans/{plan_id}/follow", headers=rohan).status_code == 404
    assert ctx.client.get("/client/plans", headers=ctx.trainer).status_code == 403
    assert ctx.client.post("/client/plans", headers=ctx.owner, json=sample_plan()).status_code == 403


def test_plan_builder_rejects_duplicate_or_out_of_range_days(ctx):
    duplicate = sample_plan()
    duplicate["days"][1]["day_number"] = 1
    assert ctx.client.post("/client/plans", headers=ctx.asha, json=duplicate).status_code == 422

    too_long = sample_plan()
    too_long["days"][1]["day_number"] = 29
    assert ctx.client.post("/client/plans", headers=ctx.asha, json=too_long).status_code == 422
