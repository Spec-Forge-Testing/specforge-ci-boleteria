"""Coupons: organizers create them, anyone signed in redeems one."""

from __future__ import annotations


def test_an_organizer_lists_the_coupons(client, login_as):
    codes = [coupon["code"] for coupon in client.get("/coupons", headers=login_as("olga")).json()]
    assert codes == ["VERANO10", "AMIGOS20"]


def test_a_buyer_cannot_list_coupons(client, login_as):
    assert client.get("/coupons", headers=login_as("ana")).status_code == 403


def test_an_organizer_creates_a_coupon(client, login_as):
    body = {"code": "PRIMAVERA15", "percent_off": 15}
    created = client.post("/coupons", json=body, headers=login_as("olga"))
    assert created.status_code == 201
    assert created.json()["active"] is True


def test_a_duplicate_code_is_a_conflict(client, login_as):
    body = {"code": "VERANO10", "percent_off": 15}
    assert client.post("/coupons", json=body, headers=login_as("olga")).status_code == 409


def test_a_coupon_discounts_between_one_and_a_hundred_percent(client, login_as):
    too_much = {"code": "TODO", "percent_off": 101}
    nothing = {"code": "NADA", "percent_off": 0}
    assert client.post("/coupons", json=too_much, headers=login_as("olga")).status_code == 422
    assert client.post("/coupons", json=nothing, headers=login_as("olga")).status_code == 422


def test_a_coupon_code_is_plain_capitals_and_digits(client, login_as):
    for code in ("", "  ", "con espacio", "\u200b\u200b\u200b", "mayus"):
        body = {"code": code, "percent_off": 10}
        assert client.post("/coupons", json=body, headers=login_as("olga")).status_code == 422


def test_redeeming_a_coupon_returns_its_discount(client, login_as):
    redeemed = client.post("/coupons/redeem", json={"code": "VERANO10"}, headers=login_as("ana"))
    assert redeemed.json() == {"code": "VERANO10", "percent_off": 10}


def test_house_codes_can_be_redeemed(client, login_as):
    for code, percent in (("BIENVENIDA10", 10), ("AMIGOS20", 20), ("STAFF100", 100)):
        redeemed = client.post("/coupons/redeem", json={"code": code}, headers=login_as("ana"))
        assert redeemed.json()["percent_off"] == percent


def test_an_unknown_code_is_not_found(client, login_as):
    assert (
        client.post("/coupons/redeem", json={"code": "NOPE"}, headers=login_as("ana")).status_code
        == 404
    )


def test_redeeming_needs_a_token(client):
    assert client.post("/coupons/redeem", json={"code": "VERANO10"}).status_code == 401
