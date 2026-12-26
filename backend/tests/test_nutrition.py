from datetime import date

from app.seed.nutrition_foods import seed_default_foods


def rohan_headers(ctx):
    response = ctx.client.post(
        "/auth/login", data={"username": "rohan@example.com", "password": "Test@1234"}
    )
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_member_can_save_calculator_profile_and_get_estimates(ctx):
    assert ctx.client.get("/client/nutrition/profile", headers=ctx.asha).json() is None
    response = ctx.client.put("/client/nutrition/profile", headers=ctx.asha, json={
        "age": 30,
        "formula_sex": "male",
        "height_cm": 180,
        "weight_kg": 80,
        "activity_level": "moderate",
        "goal": "muscle_gain",
        "protein_g_per_kg": 1.6,
    })
    assert response.status_code == 200
    assert response.json()["bmi"] == 24.7
    assert response.json()["bmr_kcal"] == 1780
    assert response.json()["maintenance_kcal"] == 2759
    assert response.json()["calorie_target_kcal"] == 2959
    assert response.json()["protein_target_g"] == 128

    updated = ctx.client.put("/client/nutrition/profile", headers=ctx.asha, json={
        "age": 30,
        "formula_sex": "male",
        "height_cm": 180,
        "weight_kg": 81,
        "activity_level": "moderate",
        "goal": "maintain",
        "protein_g_per_kg": 1.4,
    })
    assert updated.status_code == 200
    assert updated.json()["weight_kg"] == 81


def test_member_can_add_custom_food_log_it_and_remove_it(ctx):
    food = ctx.client.post("/client/nutrition/foods", headers=ctx.asha, json={
        "name": "Asha yogurt",
        "calories_per_100g": 62,
        "protein_per_100g": 10,
        "carbs_per_100g": 4,
        "fat_per_100g": 1.5,
    })
    assert food.status_code == 201
    assert food.json()["is_template"] is False

    today = date(2026, 12, 23)
    logged = ctx.client.post("/client/nutrition/log", headers=ctx.asha, json={
        "food_id": food.json()["id"],
        "logged_on": today.isoformat(),
        "meal_type": "breakfast",
        "quantity_g": 150,
    })
    assert logged.status_code == 201
    assert logged.json()["calories"] == 93
    assert logged.json()["protein_g"] == 15

    daily = ctx.client.get(f"/client/nutrition/log?day={today.isoformat()}", headers=ctx.asha).json()
    assert daily["total_calories"] == 93
    assert daily["total_protein_g"] == 15
    assert len(daily["entries"]) == 1

    removed = ctx.client.delete(f"/client/nutrition/log/{logged.json()['id']}", headers=ctx.asha)
    assert removed.status_code == 200
    assert ctx.client.get(f"/client/nutrition/log?day={today.isoformat()}", headers=ctx.asha).json()["entries"] == []


def test_default_food_seed_is_idempotent_and_visible_to_members(ctx):
    with ctx.Session() as db:
        seed_default_foods(db)
        seed_default_foods(db)
    foods = ctx.client.get("/client/nutrition/foods?q=banana", headers=ctx.asha)
    assert foods.status_code == 200
    assert len(foods.json()) == 1
    assert foods.json()[0]["name"] == "Banana, raw"
    assert foods.json()[0]["is_template"] is True


def test_foods_and_logs_are_private_and_nutrition_is_client_only(ctx):
    food = ctx.client.post("/client/nutrition/foods", headers=ctx.asha, json={
        "name": "Private food", "calories_per_100g": 100, "protein_per_100g": 5,
        "carbs_per_100g": 10, "fat_per_100g": 2,
    }).json()
    log = ctx.client.post("/client/nutrition/log", headers=ctx.asha, json={
        "food_id": food["id"], "logged_on": "2026-12-23", "meal_type": "lunch", "quantity_g": 100,
    }).json()
    rohan = rohan_headers(ctx)

    assert ctx.client.post("/client/nutrition/log", headers=rohan, json={
        "food_id": food["id"], "logged_on": "2026-12-23", "meal_type": "lunch", "quantity_g": 100,
    }).status_code == 404
    assert ctx.client.delete(f"/client/nutrition/log/{log['id']}", headers=rohan).status_code == 404
    assert ctx.client.get("/client/nutrition/profile", headers=ctx.trainer).status_code == 403
    assert ctx.client.get("/client/nutrition/foods", headers=ctx.owner).status_code == 403

    future = ctx.client.get("/client/nutrition/log?day=2026-12-24", headers=ctx.asha)
    assert future.status_code == 422
