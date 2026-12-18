"""Orders: quoting, reserving, reading, paying, transferring and cancelling."""

from __future__ import annotations

ORDER = {"show_id": 3, "seats": 2, "coupon_code": ""}


def place(client, headers, **changes):
    return client.post("/orders", json={**ORDER, **changes}, headers=headers)


def test_a_quote_adds_the_service_fee(client):
    quote = client.post("/orders/quote", json=ORDER).json()
    assert quote["subtotal_cents"] == 5_600_000
    assert quote["service_fee_cents"] == 560_000
    assert quote["total_cents"] == 6_160_000


def test_a_coupon_discounts_the_subtotal_and_keeps_the_fee(client):
    quote = client.post("/orders/quote", json={**ORDER, "coupon_code": "VERANO10"}).json()
    assert quote["discount_cents"] == 560_000
    assert quote["total_cents"] == 5_600_000 - 560_000 + 560_000


def test_a_quote_refuses_an_unknown_coupon(client):
    assert client.post("/orders/quote", json={**ORDER, "coupon_code": "NOPE"}).status_code == 404


def test_a_coupon_covers_at_most_four_seats(client):
    four = client.post("/orders/quote", json={**ORDER, "seats": 4, "coupon_code": "VERANO10"})
    five = client.post("/orders/quote", json={**ORDER, "seats": 5, "coupon_code": "VERANO10"})
    assert four.status_code == 200
    assert five.status_code == 400


def test_an_order_holds_between_one_and_eight_seats(client):
    assert client.post("/orders/quote", json={**ORDER, "seats": 8}).status_code == 200
    assert client.post("/orders/quote", json={**ORDER, "seats": 9}).status_code == 422
    assert client.post("/orders/quote", json={**ORDER, "seats": 0}).status_code == 422


def test_quoting_an_unknown_show_is_not_found(client):
    assert client.post("/orders/quote", json={**ORDER, "show_id": 999}).status_code == 404


def test_reserving_pays_only_a_deposit(client, login_as):
    created = place(client, login_as("ana"))
    assert created.status_code == 201
    order = created.json()
    assert order["status"] == "reserved"
    assert order["paid_cents"] == order["total_cents"] * 20 // 100


def test_reserving_takes_the_seats_from_the_show(client, login_as):
    before = client.get("/shows/3").json()["free_seats"]
    place(client, login_as("ana"), seats=3)
    assert client.get("/shows/3").json()["free_seats"] == before - 3


def test_reserving_more_seats_than_left_is_refused(client, login_as):
    assert place(client, login_as("ana"), show_id=6, seats=8).status_code == 409


def test_ordering_needs_a_token(client):
    assert client.post("/orders", json=ORDER).status_code == 401


def test_a_buyer_lists_only_their_own_orders(client, login_as):
    mine = client.get("/orders", headers=login_as("ana")).json()
    assert [order["id"] for order in mine] == [1]


def test_a_buyer_reads_their_own_order(client, login_as):
    assert client.get("/orders/1", headers=login_as("ana")).json()["status"] == "paid"


def test_a_buyer_cannot_read_someone_elses_order(client, login_as):
    assert client.get("/orders/2", headers=login_as("ana")).status_code == 403


def test_an_unknown_order_is_not_found(client, login_as):
    assert client.get("/orders/999", headers=login_as("ana")).status_code == 404


def test_paying_a_reserved_order_completes_the_payment(client, login_as):
    paid = client.post("/orders/2/pay", json={"method": "card"}, headers=login_as("beto"))
    assert paid.status_code == 200
    assert paid.json()["status"] == "paid"
    assert paid.json()["paid_cents"] == paid.json()["total_cents"]


def test_a_paid_order_cannot_be_paid_again(client, login_as):
    again = client.post("/orders/1/pay", json={"method": "card"}, headers=login_as("ana"))
    assert again.status_code == 409


def test_nobody_pays_for_an_order_that_is_not_theirs(client, login_as):
    other = client.post("/orders/2/pay", json={"method": "card"}, headers=login_as("ana"))
    assert other.status_code == 403


def test_cancelling_a_reservation_frees_the_seats(client, login_as):
    before = client.get("/shows/5").json()["free_seats"]
    assert client.delete("/orders/2", headers=login_as("beto")).status_code == 204
    assert client.get("/shows/5").json()["free_seats"] == before + 4
    assert client.get("/orders/2", headers=login_as("beto")).status_code == 404


def test_a_paid_order_cannot_be_cancelled(client, login_as):
    assert client.delete("/orders/1", headers=login_as("ana")).status_code == 409


def test_an_order_is_transferred_to_another_buyer(client, login_as):
    moved = client.post("/orders/1/transfer", json={"to_buyer_id": 2}, headers=login_as("ana"))
    assert moved.status_code == 200
    assert moved.json()["buyer_id"] == 2


def test_an_order_cannot_be_transferred_to_its_holder(client, login_as):
    same = client.post("/orders/1/transfer", json={"to_buyer_id": 1}, headers=login_as("ana"))
    assert same.status_code == 400


def test_an_order_cannot_be_transferred_to_an_organizer(client, login_as):
    to_staff = client.post("/orders/1/transfer", json={"to_buyer_id": 3}, headers=login_as("ana"))
    assert to_staff.status_code == 400


def test_an_order_cannot_be_transferred_to_nobody(client, login_as):
    nobody = client.post("/orders/1/transfer", json={"to_buyer_id": 999}, headers=login_as("ana"))
    assert nobody.status_code == 404
