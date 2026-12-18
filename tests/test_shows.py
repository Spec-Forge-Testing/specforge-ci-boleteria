"""Shows: the dated performances of an event and their seats by sector."""

from __future__ import annotations

NEW_SHOW = {"starts_at": 1_797_120_000, "duration_seconds": 9_000, "price_cents": 3_500_000}


def test_an_event_lists_its_shows(client):
    shows = client.get("/events/1/shows").json()
    assert [show["id"] for show in shows] == [1, 2]


def test_an_organizer_creates_a_show(client, login_as):
    created = client.post("/events/3/shows", json=NEW_SHOW, headers=login_as("olga"))
    assert created.status_code == 201
    assert created.json()["capacity"] == 900
    assert created.json()["free_seats"] == 900


def test_a_show_lasts_at_least_a_second_and_ends_when_its_duration_is_up(client, login_as):
    created = client.post("/events/3/shows", json=NEW_SHOW, headers=login_as("olga")).json()
    assert created["ends_at"] == NEW_SHOW["starts_at"] + NEW_SHOW["duration_seconds"]
    for duration in (0, -5):
        body = {**NEW_SHOW, "duration_seconds": duration}
        assert (
            client.post("/events/3/shows", json=body, headers=login_as("olga")).status_code == 422
        )


def test_a_show_cannot_start_before_1970_or_cost_less_than_nothing(client, login_as):
    early = {**NEW_SHOW, "starts_at": -1}
    free = {**NEW_SHOW, "price_cents": -1}
    assert client.post("/events/3/shows", json=early, headers=login_as("olga")).status_code == 422
    assert client.post("/events/3/shows", json=free, headers=login_as("olga")).status_code == 422


def test_a_buyer_cannot_create_a_show(client, login_as):
    assert client.post("/events/3/shows", json=NEW_SHOW, headers=login_as("ana")).status_code == 403


def test_a_show_is_read_by_id(client):
    assert client.get("/shows/1").json()["event_id"] == 1
    assert client.get("/shows/999").status_code == 404


def test_seats_are_split_by_sector(client):
    general = client.get("/shows/1/seats").json()
    balcony = client.get("/shows/1/seats", params={"sector": "balcony"}).json()
    assert general["free_seats"] == 4198
    assert balcony["free_seats"] == 1199
    assert balcony["price_cents"] == 4_500_000 * 115 // 100


def test_the_vip_sector_has_seats_and_a_price(client):
    vip = client.get("/shows/1/seats", params={"sector": "vip"})
    assert vip.status_code == 200
    assert vip.json()["free_seats"] == 599
    assert vip.json()["price_cents"] > 4_500_000
