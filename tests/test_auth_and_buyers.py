"""Signing in, signing up and the caller's own profile."""

from __future__ import annotations

NEW_BUYER = {"name": "Dana Ruiz", "email": "dana@example.com", "password": "dana-2026"}


def test_login_returns_a_token(client):
    answer = client.post("/auth/login", json={"email": "ana@example.com", "password": "ana-2026"})
    assert answer.status_code == 200
    assert answer.json()["token"]


def test_login_with_a_wrong_password_is_refused(client):
    answer = client.post("/auth/login", json={"email": "ana@example.com", "password": "nope"})
    assert answer.status_code == 401


def test_a_new_buyer_can_sign_in(client):
    created = client.post("/buyers", json=NEW_BUYER)
    assert created.status_code == 201
    assert created.json()["role"] == "buyer"
    signed = client.post("/auth/login", json={"email": "dana@example.com", "password": "dana-2026"})
    assert signed.status_code == 200


def test_a_new_buyer_cannot_make_itself_an_admin(client):
    created = client.post("/buyers", json={**NEW_BUYER, "is_admin": True, "role": "admin"})
    assert created.status_code == 201
    assert created.json()["is_admin"] is False
    assert created.json()["role"] == "buyer"


def test_a_buyer_needs_a_password_and_a_name(client):
    assert client.post("/buyers", json={**NEW_BUYER, "password": ""}).status_code == 422
    assert client.post("/buyers", json={**NEW_BUYER, "name": "   "}).status_code == 422


def test_profile_needs_a_token(client):
    assert client.get("/buyers/me").status_code == 401


def test_profile_never_shows_the_password_hash(client, login_as):
    profile = client.get("/buyers/me", headers=login_as("ana"))
    assert profile.status_code == 200
    assert profile.json()["email"] == "ana@example.com"
    assert "password_hash" not in profile.json()
