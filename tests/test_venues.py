"""Venues: listing, creating and reading them."""

from __future__ import annotations


def test_venues_are_listed(client):
    names = [venue["name"] for venue in client.get("/venues").json()]
    assert "Teatro del Puerto" in names


def test_a_signed_in_user_creates_a_venue(client, login_as):
    body = {"name": "Club Niceto", "city": "Buenos Aires", "capacity": 900}
    created = client.post("/venues", json=body, headers=login_as("olga"))
    assert created.status_code == 201
    assert client.get(f"/venues/{created.json()['id']}").json()["name"] == "Club Niceto"


def test_creating_a_venue_needs_a_token(client):
    body = {"name": "Club Niceto", "city": "Buenos Aires", "capacity": 900}
    assert client.post("/venues", json=body).status_code == 401


def test_an_unknown_venue_is_not_found(client):
    assert client.get("/venues/999").status_code == 404


def test_a_venue_needs_a_name_a_city_and_a_sensible_capacity(client, login_as):
    base = {"name": "Club Niceto", "city": "Buenos Aires", "capacity": 900}
    for change in ({"name": ""}, {"city": " "}, {"capacity": 0}, {"capacity": 100_001}):
        answer = client.post("/venues", json={**base, **change}, headers=login_as("olga"))
        assert answer.status_code == 422
