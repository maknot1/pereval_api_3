from __future__ import annotations

from app.db import PerevalRepository
from app.schemas import PerevalIn


class FakeCursor:
    def __init__(self, row):
        self.row = row
        self.executed = []
        self.description = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, cursor):
        self.cursor_instance = cursor
        self.rollback_called = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def cursor(self):
        return self.cursor_instance

    def rollback(self):
        self.rollback_called = True


class FakeDatabase:
    def __init__(self, cursor):
        self.connection = FakeConnection(cursor)

    def get_connection(self):
        return self.connection


def test_decode_image_from_base64():
    assert PerevalRepository._decode_image("ZmFrZQ==") == b"fake"


def test_decode_image_from_data_url():
    data_url = "data:image/png;base64,ZmFrZQ=="
    assert PerevalRepository._decode_image(data_url) == b"fake"


def test_check_protected_user_fields_detects_change():
    current_user = {
        "email": "old@example.com",
        "fam": "Пупкин",
        "name": "Василий",
        "otc": "Иванович",
        "phone": "+7 555 55 55",
    }
    new_user = dict(current_user)
    new_user["email"] = "new@example.com"

    message = PerevalRepository._check_protected_user_fields(current_user, new_user)

    assert message == "Нельзя изменять email пользователя"


def test_update_pereval_rejects_not_new_status(sample_payload):
    payload = PerevalIn.model_validate(sample_payload)
    row = (1, "accepted", 1, "qwerty@mail.ru", "Пупкин", "Василий", "Иванович", "+7 555 55 55")
    cursor = FakeCursor(row)
    repository = PerevalRepository(FakeDatabase(cursor))

    state, message = repository.update_pereval(1, payload)

    assert state == 0
    assert "статус записи 'accepted'" in message


def test_update_pereval_rejects_user_field_change(sample_payload):
    changed_payload = dict(sample_payload)
    changed_payload["user"] = dict(sample_payload["user"])
    changed_payload["user"]["phone"] = "+7 000 00 00"
    payload = PerevalIn.model_validate(changed_payload)
    row = (1, "new", 1, "qwerty@mail.ru", "Пупкин", "Василий", "Иванович", "+7 555 55 55")
    cursor = FakeCursor(row)
    repository = PerevalRepository(FakeDatabase(cursor))

    state, message = repository.update_pereval(1, payload)

    assert state == 0
    assert message == "Нельзя изменять номер телефона пользователя"


def test_update_pereval_success(sample_payload):
    payload = PerevalIn.model_validate(sample_payload)
    row = (1, "new", 1, "qwerty@mail.ru", "Пупкин", "Василий", "Иванович", "+7 555 55 55")
    cursor = FakeCursor(row)
    repository = PerevalRepository(FakeDatabase(cursor))

    state, message = repository.update_pereval(1, payload)

    assert state == 1
    assert message is None
    executed_sql = "\n".join(query for query, params in cursor.executed)
    assert "UPDATE coords" in executed_sql
    assert "UPDATE pereval_added" in executed_sql
    assert "DELETE FROM pereval_images" in executed_sql
