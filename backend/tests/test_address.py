from types import SimpleNamespace

from flask import Flask

from api.address import address_blueprint
from domain.models import AddressSuggestion


class FakeAddressService:
    def autocomplete(self, query, limit):
        assert query == "Auckland"
        assert limit == 5
        return [
            AddressSuggestion(
                address_id=123,
                full_address="123 Main Street",
            )
        ]


def create_test_app():
    app = Flask(__name__)
    app.container = SimpleNamespace(
        address_service=FakeAddressService()
    )
    app.register_blueprint(address_blueprint)
    return app


def test_address_search_returns_results():
    client = create_test_app().test_client()

    response = client.get(
        "/v1/address/search?q=Auckland&limit=5"
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "results": [
            {
                "id": 123,
                "address": "123 Main Street",
            }
        ]
    }


def test_address_search_validates_query():
    client = create_test_app().test_client()

    response = client.get(
        "/v1/address/search?q=ab"
    )

    assert response.status_code == 400
