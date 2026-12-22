import pytest
from types import SimpleNamespace

from flask import Flask

from api.address import address_blueprint
from domain.models import AddressSuggestion


class FakeAddressService:
    def __init__(self):
        self.calls = []

    def autocomplete(self, query, limit):
        self.calls.append((query, limit))
        return [
            AddressSuggestion(
                address_id=123,
                full_address="123 Main Street",
            )
        ]


def create_test_app():
    app = Flask(__name__)
    app.container = SimpleNamespace(address_service=FakeAddressService())
    app.register_blueprint(address_blueprint)
    return app


def test_address_search_returns_results():
    client = create_test_app().test_client()

    response = client.get("/v1/address/search?q=Auckland&limit=5")

    assert response.status_code == 200
    assert response.get_json() == {
        "results": [
            {
                "id": 123,
                "address": "123 Main Street",
            }
        ]
    }
    assert client.application.container.address_service.calls == [("Auckland", 5)]


def test_address_search_accepts_address_alias_and_default_limit():
    client = create_test_app().test_client()

    response = client.get("/v1/address/search?address=Queen%20Street")

    assert response.status_code == 200
    assert client.application.container.address_service.calls == [("Queen Street", 10)]


@pytest.mark.parametrize(
    "query",
    ["", "  ", "ab", "a" * 101],
)
def test_address_search_rejects_invalid_query_lengths(query):
    client = create_test_app().test_client()

    response = client.get(
        "/v1/address/search",
        query_string={"q": query},
    )

    assert response.status_code == 400
    assert client.application.container.address_service.calls == []


@pytest.mark.parametrize(
    "limit",
    ["not-an-integer", "0", "-1", "21", "1.5"],
)
def test_address_search_rejects_invalid_limits(limit):
    client = create_test_app().test_client()

    response = client.get(
        "/v1/address/search",
        query_string={"q": "Auckland", "limit": limit},
    )

    assert response.status_code == 400
    assert client.application.container.address_service.calls == []
