import re

import allure
import pytest

from app import create_app
from app.domain.records import VehicleRecord
from app.providers.base import VinProvider
from app.services.lookup import LookupService
from config.settings import Settings


class FakeProvider(VinProvider):
    name = "fake"
    display_name = "Fake provider"
    needs_key = False
    timeout_s = 1.0

    def __init__(self, settings, fields: dict | None = None):
        super().__init__(settings)
        self._fields = fields or {"make": "Honda", "model": "Accord", "year": 2003}

    def fetch(self, vin: str) -> dict:
        return dict(self._fields)

    def to_record(self, raw: dict) -> VehicleRecord:
        record = VehicleRecord()
        for name, value in raw.items():
            record.set(name, value, str(value), self.name)
        return record


@pytest.fixture
def settings(tmp_path):
    return Settings(vin_db_path=str(tmp_path / "test.sqlite3"), testing=True)


@pytest.fixture
def app(settings):
    app = create_app(settings)
    app.config["TESTING"] = True
    app.config["LOOKUP_SERVICE"] = LookupService(
        settings, providers=[FakeProvider(settings)]
    )
    return app


@pytest.fixture
def client(app):
    test_client = app.test_client()
    send = test_client.open

    def traced_open(*args, **kwargs):
        response = send(*args, **kwargs)
        method = kwargs.get("method", "GET")
        path = args[0] if args else kwargs.get("path", "")
        with allure.step(f"{method} {path} returned {response.status_code}"):
            if response.is_json:
                allure.attach(
                    response.get_data(as_text=True),
                    name="response body",
                    attachment_type=allure.attachment_type.JSON,
                )
            else:
                allure.attach(
                    response.get_data(as_text=True)[:2000],
                    name="response body (first 2000 characters)",
                    attachment_type=allure.attachment_type.TEXT,
                )
        return response

    test_client.open = traced_open
    return test_client


def pytest_collection_modifyitems(items):
    """Give each test a plain-English Allure title, unless it already has one."""
    for item in items:
        function = getattr(item, "function", None)
        if function is None or hasattr(function, "__allure_display_name__"):
            continue
        words = re.sub(r"^test_", "", function.__name__).replace("_", " ")
        function.__allure_display_name__ = words[:1].upper() + words[1:]


@pytest.fixture(autouse=True)
def _allure_context(request):
    """Name the story after the test class and show a readable parametrize case."""
    if request.node.cls is not None:
        words = re.sub(r"(?<!^)(?=[A-Z])", " ", request.node.cls.__name__.removeprefix("Test"))
        story = " ".join(
            word.upper() if word.lower() in {"vin", "api"} else word.lower()
            for word in words.split()
        )
        allure.dynamic.story(story[:1].upper() + story[1:])
    callspec = getattr(request.node, "callspec", None)
    if callspec is not None:
        for name in callspec.params:
            allure.dynamic.parameter(name, "", mode=allure.parameter_mode.HIDDEN)
        allure.dynamic.parameter("case", callspec.id)
