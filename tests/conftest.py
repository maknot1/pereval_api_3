from __future__ import annotations

import sys
import types
from copy import deepcopy

import pytest


# Позволяет запускать unit-тесты в среде без установленного psycopg2.
# В рабочем проекте используется настоящий psycopg2-binary из requirements.txt.
try:
    import psycopg2  # noqa: F401
except ModuleNotFoundError:
    psycopg2_stub = types.ModuleType("psycopg2")
    extras_stub = types.ModuleType("psycopg2.extras")

    class Json:
        def __init__(self, value):
            self.value = value

    psycopg2_stub.Error = Exception
    psycopg2_stub.Binary = lambda value: value
    psycopg2_stub.connect = lambda *args, **kwargs: None
    extras_stub.Json = Json

    sys.modules["psycopg2"] = psycopg2_stub
    sys.modules["psycopg2.extras"] = extras_stub


@pytest.fixture
def sample_payload() -> dict:
    return {
        "beauty_title": "пер.",
        "title": "Пхия",
        "other_titles": "Триев",
        "connect": "",
        "add_time": "2021-09-22T13:18:13",
        "user": {
            "email": "qwerty@mail.ru",
            "fam": "Пупкин",
            "name": "Василий",
            "otc": "Иванович",
            "phone": "+7 555 55 55",
        },
        "coords": {
            "latitude": 45.3842,
            "longitude": 7.1525,
            "height": 1200,
        },
        "level": {
            "winter": "",
            "summer": "1А",
            "autumn": "1А",
            "spring": "",
        },
        "images": [
            {
                "data": "ZmFrZQ==",
                "title": "Седловина",
            }
        ],
    }


@pytest.fixture
def sample_response(sample_payload) -> dict:
    response = deepcopy(sample_payload)
    response["id"] = 1
    response["status"] = "new"
    return response
