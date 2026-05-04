from __future__ import annotations

from fastapi.testclient import TestClient

from app import main as main_module


class FakeRepository:
    def __init__(self, sample_response):
        self.sample_response = sample_response

    def add_pereval(self, payload):
        return 1

    def get_pereval_by_id(self, pereval_id: int):
        if pereval_id == 404:
            return None
        return self.sample_response

    def update_pereval(self, pereval_id: int, payload):
        if pereval_id == 2:
            return 0, "Нельзя изменять email пользователя"
        return 1, None

    def get_perevals_by_user_email(self, email: str):
        return [self.sample_response]


def test_post_and_get_submit_data(monkeypatch, sample_payload, sample_response):
    monkeypatch.setattr(main_module, "repository", FakeRepository(sample_response))
    client = TestClient(main_module.app)

    post_response = client.post("/submitData", json=sample_payload)
    assert post_response.status_code == 200
    assert post_response.json() == {"status": 200, "message": None, "id": 1}

    get_response = client.get("/submitData/1")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == 1
    assert get_response.json()["status"] == "new"
    assert get_response.json()["title"] == "Пхия"


def test_get_submit_data_not_found(monkeypatch, sample_response):
    monkeypatch.setattr(main_module, "repository", FakeRepository(sample_response))
    client = TestClient(main_module.app)

    response = client.get("/submitData/404")

    assert response.status_code == 404
    assert response.json() == {"status": 404, "message": "Запись не найдена", "id": 404}


def test_patch_submit_data(monkeypatch, sample_payload, sample_response):
    monkeypatch.setattr(main_module, "repository", FakeRepository(sample_response))
    client = TestClient(main_module.app)

    response = client.patch("/submitData/1", json=sample_payload)

    assert response.status_code == 200
    assert response.json() == {"state": 1, "message": None}


def test_patch_submit_data_protected_user_fields(monkeypatch, sample_payload, sample_response):
    monkeypatch.setattr(main_module, "repository", FakeRepository(sample_response))
    client = TestClient(main_module.app)

    response = client.patch("/submitData/2", json=sample_payload)

    assert response.status_code == 200
    assert response.json() == {"state": 0, "message": "Нельзя изменять email пользователя"}


def test_get_submit_data_by_user_email(monkeypatch, sample_response):
    monkeypatch.setattr(main_module, "repository", FakeRepository(sample_response))
    client = TestClient(main_module.app)

    response = client.get("/submitData/?user__email=qwerty@mail.ru")

    assert response.status_code == 200
    assert response.json()[0]["user"]["email"] == "qwerty@mail.ru"


def test_submit_data_validation_error(monkeypatch, sample_payload, sample_response):
    monkeypatch.setattr(main_module, "repository", FakeRepository(sample_response))
    client = TestClient(main_module.app)
    invalid_payload = dict(sample_payload)
    invalid_payload["images"] = []

    response = client.post("/submitData", json=invalid_payload)

    assert response.status_code == 400
    assert response.json()["status"] == 400
    assert response.json()["id"] is None
    assert "images" in response.json()["message"]
