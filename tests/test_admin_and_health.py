"""The back office is for admins; the health check is open."""

from __future__ import annotations


def test_health_is_open(client):
    assert client.get("/health").json() == {"ok": True}


def test_an_admin_reads_the_payouts(client, login_as):
    payouts = client.get("/admin/payouts", headers=login_as("admin"))
    assert payouts.status_code == 200
    assert len(payouts.json()) == 2


def test_payouts_are_not_for_anyone_else(client, login_as):
    assert client.get("/admin/payouts").status_code == 401
    assert client.get("/admin/payouts", headers=login_as("olga")).status_code == 403
    assert client.get("/admin/payouts", headers=login_as("ana")).status_code == 403


def test_an_admin_reads_the_box_office_health(client, login_as):
    health = client.get("/admin/health", headers=login_as("admin")).json()
    assert health == {"ok": True, "events": 4, "shows": 6, "open_orders": 4}


def test_the_box_office_health_is_not_for_buyers(client, login_as):
    assert client.get("/admin/health", headers=login_as("ana")).status_code == 403
