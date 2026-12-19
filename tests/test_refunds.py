"""Refunds: giving money back for an order, in one go or in parts."""

from __future__ import annotations


def refund(client, headers, order_id, amount_cents):
    body = {"amount_cents": amount_cents}
    return client.post(f"/orders/{order_id}/refund", json=body, headers=headers)


def test_a_partial_refund_is_recorded(client, login_as):
    answer = refund(client, login_as("ana"), 1, 1_000_000)
    assert answer.status_code == 200
    assert answer.json()["refunded_cents"] == 1_000_000
    assert answer.json()["status"] == "paid"


def test_refunding_everything_closes_the_order_and_frees_the_seats(client, login_as):
    free_before = client.get("/shows/1").json()["free_seats"]
    paid = client.get("/orders/1", headers=login_as("ana")).json()["paid_cents"]
    answer = refund(client, login_as("ana"), 1, paid)
    assert answer.json()["status"] == "refunded"
    assert client.get("/shows/1").json()["free_seats"] == free_before + 2


def test_two_partial_refunds_add_up(client, login_as):
    refund(client, login_as("ana"), 1, 500_000)
    second = refund(client, login_as("ana"), 1, 700_000)
    assert second.json()["refunded_cents"] == 1_200_000


def test_a_refund_must_be_at_least_one_cent(client, login_as):
    assert refund(client, login_as("ana"), 1, 0).status_code == 422
    assert refund(client, login_as("ana"), 1, -5).status_code == 422


def test_a_reserved_order_can_be_refunded_its_deposit(client, login_as):
    deposit = client.get("/orders/2", headers=login_as("beto")).json()["paid_cents"]
    assert refund(client, login_as("beto"), 2, deposit).json()["status"] == "refunded"


def test_a_refunded_order_cannot_be_refunded_again(client, login_as):
    paid = client.get("/orders/1", headers=login_as("ana")).json()["paid_cents"]
    refund(client, login_as("ana"), 1, paid)
    assert refund(client, login_as("ana"), 1, 1).status_code == 409


def test_an_unknown_order_is_not_found(client, login_as):
    assert refund(client, login_as("ana"), 999, 100).status_code == 404


def test_refunds_need_a_token(client):
    assert client.post("/orders/1/refund", json={"amount_cents": 100}).status_code == 401


def test_an_organizer_cannot_refund(client, login_as):
    assert refund(client, login_as("olga"), 1, 100).status_code == 403
