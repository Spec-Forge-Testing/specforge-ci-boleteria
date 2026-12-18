"""Shared fixtures: a client over the app and a fresh copy of the opening data per test."""

from __future__ import annotations

from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from boleteria import seed
from boleteria.app import app

Headers = dict[str, str]


@pytest.fixture(autouse=True)
def opening_data() -> Iterator[None]:
    seed.load()
    yield


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def login_as(client: TestClient) -> Callable[[str], Headers]:
    """Bearer headers for one of the seeded users (ana, beto, olga, admin, carla)."""

    def sign_in(name: str) -> Headers:
        emails = {
            "ana": "ana@example.com",
            "beto": "beto@example.com",
            "olga": "olga@ritmo-producciones.example",
            "admin": "admin@boleteria.example",
            "carla": "carla@example.com",
        }
        answer = client.post(
            "/auth/login", json={"email": emails[name], "password": f"{name}-2026"}
        )
        assert answer.status_code == 200
        return {"Authorization": f"Bearer {answer.json()['token']}"}

    return sign_in
