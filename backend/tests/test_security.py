from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


def test_correct_password_passes():
    h = hash_password("Test@1234")
    assert verify_password("Test@1234", h) is True


def test_wrong_password_fails():
    h = hash_password("Test@1234")
    assert verify_password("wrong", h) is False


def test_same_password_gives_different_hashes():
    assert hash_password("Test@1234") != hash_password("Test@1234")


def test_token_roundtrip():
    token = create_access_token(5, "trainer")
    data = decode_access_token(token)
    assert data["sub"] == "5"
    assert data["role"] == "trainer"


def test_tampered_token_is_rejected():
    token = create_access_token(5, "client")
    assert decode_access_token(token + "x") is None


def test_public_registration_cannot_choose_an_elevated_role(ctx):
    response = ctx.client.post("/auth/register", json={
        "name": "Role Escalation Attempt",
        "email": "role-attack@example.com",
        "password": "SafePass123",
        "role": "owner",
        "is_admin": True,
    })
    assert response.status_code == 201
    assert response.json()["role"] == "client"


def test_markup_and_sql_payloads_remain_user_data(ctx):
    name = "<script>alert(1)</script>'); DROP TABLE users;--"
    response = ctx.client.post("/auth/register", json={
        "name": name,
        "email": "payload@example.com",
        "password": "SafePass123",
    })
    assert response.status_code == 201
    assert response.json()["name"] == name
    assert ctx.client.get("/auth/me", headers=ctx.owner).status_code == 200


def test_direct_admin_paths_are_not_available(ctx):
    assert ctx.client.get("/admin").status_code == 404
    assert ctx.client.get("/owner/payments").status_code == 401
    assert ctx.client.get("/owner/plans", headers=ctx.asha).status_code == 403


def test_login_limits_repeated_guesses_and_returns_retry_after(ctx):
    for _ in range(10):
        response = ctx.client.post(
            "/auth/login", data={"username": "owner@example.com", "password": "WrongPass123"}
        )
        assert response.status_code == 401

    blocked = ctx.client.post(
        "/auth/login", data={"username": "owner@example.com", "password": "WrongPass123"}
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_unknown_user_login_uses_same_error_and_is_rate_limited(ctx):
    for _ in range(10):
        response = ctx.client.post(
            "/auth/login", data={"username": "nobody@example.com", "password": "WrongPass123"}
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "Incorrect email or password"

    blocked = ctx.client.post(
        "/auth/login", data={"username": "nobody@example.com", "password": "WrongPass123"}
    )
    assert blocked.status_code == 429
