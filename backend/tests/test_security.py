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