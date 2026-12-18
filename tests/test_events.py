"""Events: browsing, searching, creating, updating, deleting and availability."""

from __future__ import annotations

NEW_EVENT = {
    "title": "Tango en el Club",
    "description": "A milonga night.",
    "category": "music",
    "venue_id": 1,
    "capacity": 800,
}


def test_events_are_listed_and_filtered_by_category(client):
    everything = client.get("/events").json()
    comedy = client.get("/events", params={"category": "comedy"}).json()
    assert len(everything) == 4
    assert [event["title"] for event in comedy] == ["Noche de Stand-up"]


def test_search_finds_a_title(client):
    found = client.get("/events/search", params={"q": "Hamlet"})
    assert [event["title"] for event in found.json()] == ["Hamlet"]


def test_search_survives_quotes_in_the_text(client):
    assert client.get("/events/search", params={"q": "it's"}).json() == []


def test_an_event_is_read_by_id(client):
    assert client.get("/events/2").json()["title"] == "Hamlet"
    assert client.get("/events/999").status_code == 404


def test_an_organizer_creates_an_event(client, login_as):
    created = client.post("/events", json=NEW_EVENT, headers=login_as("olga"))
    assert created.status_code == 201
    assert created.json()["headline"] == "Tango en el Club"


def test_a_long_title_gets_a_short_headline(client, login_as):
    title = "A very long title for the listings page"
    created = client.post("/events", json={**NEW_EVENT, "title": title}, headers=login_as("olga"))
    assert created.json()["title"] == title
    assert created.json()["headline"] == title[:20]


def test_a_buyer_cannot_create_an_event(client, login_as):
    assert client.post("/events", json=NEW_EVENT, headers=login_as("ana")).status_code == 403


def test_an_event_cannot_outgrow_its_venue(client, login_as):
    body = {**NEW_EVENT, "capacity": 99_999}
    assert client.post("/events", json=body, headers=login_as("olga")).status_code == 409


def test_an_event_needs_a_real_title(client, login_as):
    body = {**NEW_EVENT, "title": "  "}
    assert client.post("/events", json=body, headers=login_as("olga")).status_code == 422


def test_updating_keeps_the_whole_title(client, login_as):
    title = "Festival Río Sonoro: noche de cierre"
    changed = client.put(
        "/events/1",
        json={"title": title, "description": "The closing night."},
        headers=login_as("olga"),
    )
    assert changed.status_code == 200
    assert changed.json()["title"] == title
    assert client.get("/events/1").json()["title"] == title


def test_a_buyer_cannot_update_an_event(client, login_as):
    body = {"title": "New", "description": "New"}
    assert client.put("/events/1", json=body, headers=login_as("ana")).status_code == 403


def test_an_organizer_deletes_an_event_and_its_shows(client, login_as):
    assert client.delete("/events/1", headers=login_as("olga")).status_code == 204
    assert client.get("/events/1").status_code == 404
    assert client.get("/shows/1").status_code == 404


def test_a_buyer_cannot_delete_an_event(client, login_as):
    assert client.delete("/events/1", headers=login_as("ana")).status_code == 403
    assert client.get("/events/1").status_code == 200


def test_availability_counts_free_seats(client):
    availability = client.get("/events/4/availability").json()
    assert availability == {"event_id": 4, "shows": 1, "free_seats": 2}


def test_an_event_without_shows_has_no_free_seats(client, login_as):
    created = client.post("/events", json=NEW_EVENT, headers=login_as("olga")).json()
    availability = client.get(f"/events/{created['id']}/availability").json()
    assert availability["shows"] == 0
    assert availability["free_seats"] == 0
