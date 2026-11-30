from app.infrastructure.security.passwords import (
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_password_hash_and_verify():
    hashed = hash_password("Secret123!")
    assert hashed != "Secret123!"
    assert verify_password("Secret123!", hashed)
    assert not verify_password("wrong", hashed)


def test_refresh_token_hash_is_stable():
    token = "opaque-refresh-token-value"
    assert hash_refresh_token(token) == hash_refresh_token(token)
    assert hash_refresh_token(token) != hash_refresh_token(token + "x")
