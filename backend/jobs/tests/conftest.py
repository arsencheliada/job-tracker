import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api(db):
    return APIClient()


@pytest.fixture
def create(api):
    def _create(company="Acme", position="Python Developer", **extra):
        r = api.post("/api/applications/", {"company": company, "position": position, **extra}, format="json")
        assert r.status_code == 201, r.json()
        return r.json()

    return _create


@pytest.fixture
def move(api):
    def _move(app_id, stage, index=None):
        payload = {"stage": stage} if index is None else {"stage": stage, "index": index}
        return api.post(f"/api/applications/{app_id}/move/", payload, format="json")

    return _move


@pytest.fixture
def board(api):
    def _board(stage):
        return [a["company"] for a in api.get(f"/api/applications/?stage={stage}").json()]

    return _board
