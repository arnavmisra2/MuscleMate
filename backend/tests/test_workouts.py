from datetime import date, timedelta


def log_workout(ctx, headers, training_date, entries, notes=""):
    return ctx.client.post(
        "/client/workouts",
        headers=headers,
        json={"training_date": training_date.isoformat(), "notes": notes, "entries": entries},
    )


def test_member_can_log_workout_and_see_volume_and_estimated_records(ctx):
    today = date(2026, 12, 23)
    first = log_workout(ctx, ctx.asha, today, [
        {"exercise_name": "Bench press", "sets": 3, "reps": 8, "weight_kg": 60},
    ], notes="Good session")
    second = log_workout(ctx, ctx.asha, today, [
        {"exercise_name": " bench   press ", "sets": 3, "reps": 5, "weight_kg": 70},
        {"exercise_name": "Squat", "sets": 2, "reps": 2, "weight_kg": 100},
    ])
    assert first.status_code == 201
    assert first.json()["total_volume_kg"] == 1440
    assert first.json()["entries"][0]["estimated_1rm_kg"] == 76
    assert second.status_code == 201
    assert second.json()["entries"][0]["exercise_name"] == "bench press"

    workouts = ctx.client.get("/client/workouts", headers=ctx.asha)
    assert workouts.status_code == 200
    assert workouts.json()["total"] == 2
    assert workouts.json()["items"][0]["total_volume_kg"] == 1450

    progress = ctx.client.get("/client/progress", headers=ctx.asha).json()
    assert progress["total_workouts"] == 2
    assert progress["weekly_volume"][-1] == {
        "week_start": "2026-12-21",
        "total_volume_kg": 2890,
        "workout_count": 2,
    }
    records = {record["exercise_name"].casefold(): record for record in progress["personal_records"]}
    assert records["bench press"]["estimated_1rm_kg"] == 81.7
    assert records["squat"]["estimated_1rm_kg"] == 106.7


def test_progress_fills_weeks_without_workouts(ctx):
    old_date = date(2026, 12, 23) - timedelta(weeks=2)
    response = log_workout(ctx, ctx.asha, old_date, [
        {"exercise_name": "Deadlift", "sets": 2, "reps": 5, "weight_kg": 80},
    ])
    assert response.status_code == 201
    progress = ctx.client.get("/client/progress?weeks=4", headers=ctx.asha).json()
    assert [week["week_start"] for week in progress["weekly_volume"]] == [
        "2026-11-30", "2026-12-07", "2026-12-14", "2026-12-21",
    ]
    assert [week["total_volume_kg"] for week in progress["weekly_volume"]] == [0, 800, 0, 0]


def test_workout_input_validation_and_role_access(ctx):
    future = log_workout(ctx, ctx.asha, date(2026, 12, 24), [
        {"exercise_name": "Bench press", "sets": 3, "reps": 8, "weight_kg": 60},
    ])
    assert future.status_code == 422

    too_many_reps = log_workout(ctx, ctx.asha, date(2026, 12, 23), [
        {"exercise_name": "Bench press", "sets": 3, "reps": 101, "weight_kg": 60},
    ])
    assert too_many_reps.status_code == 422
    assert ctx.client.get("/client/workouts", headers=ctx.trainer).status_code == 403
    assert ctx.client.get("/client/progress", headers=ctx.owner).status_code == 403


def test_trainer_can_only_view_assigned_client_progress(ctx):
    response = log_workout(ctx, ctx.asha, date(2026, 12, 23), [
        {"exercise_name": "Bench press", "sets": 3, "reps": 8, "weight_kg": 60},
    ])
    assert response.status_code == 201
    assigned = ctx.client.put(
        "/client/trainer", headers=ctx.asha, json={"trainer_id": ctx.ids["trainer"]}
    )
    assert assigned.status_code == 200

    progress = ctx.client.get(f"/trainer/clients/{ctx.ids['asha']}/progress", headers=ctx.trainer)
    assert progress.status_code == 200
    assert progress.json()["total_workouts"] == 1

    unassigned = ctx.client.get(f"/trainer/clients/{ctx.ids['rohan']}/progress", headers=ctx.trainer)
    assert unassigned.status_code == 404
