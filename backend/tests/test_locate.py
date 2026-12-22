import pytest
from types import SimpleNamespace

from flask import Flask

from api.locate import locate_blueprint
from schemas.address_response import AddressResponse
from schemas.location_response import LocationResponse
from schemas.locate_response import LocateResponse
from schemas.zone_response import ZoneResponse, ZoneStatus


class FakeClaimLocationService:
    def __init__(self):
        self.calls = []

    def locate(self, address):
        self.calls.append(address)
        return LocateResponse(
            request_id="test-request",
            address=AddressResponse(
                input=address,
                matched="1 Queen Street, Auckland Central",
                confidence=1.0,
            ),
            location=LocationResponse(
                lat=-36.8468,
                lon=174.7633,
            ),
            zone=ZoneResponse(
                status=ZoneStatus.MATCHED,
                id="CEN",
                name="Central",
            ),
            repairers=[],
        )


def create_test_app():
    app = Flask(__name__)
    app.container = SimpleNamespace(claim_location_service=FakeClaimLocationService())
    app.register_blueprint(locate_blueprint)
    return app


def test_locate_returns_camel_case_response():
    client = create_test_app().test_client()
    response = client.post(
        "/v1/locate",
        json={"address": "  1 Queen Street, Auckland  "},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["requestId"] == "test-request"
    assert data["location"]["lat"] == -36.8468
    assert data["zone"]["status"] == "MATCHED"
    assert client.application.container.claim_location_service.calls == ["1 Queen Street, Auckland"]


def test_locate_rejects_invalid_address():
    client = create_test_app().test_client()
    response = client.post(
        "/v1/locate",
        json={"address": "no"},
    )

    assert response.status_code == 400
    assert client.application.container.claim_location_service.calls == []


def test_locate_rejects_malformed_json():
    client = create_test_app().test_client()

    response = client.post(
        "/v1/locate",
        data="{not json",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Request body must be valid JSON"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"address": None},
        {"address": 123},
        {"address": ""},
        {"address": "1234"},
        {"address": "x" * 256},
    ],
)
def test_locate_rejects_missing_or_invalid_address(payload):
    client = create_test_app().test_client()

    response = client.post("/v1/locate", json=payload)

    assert response.status_code == 400
    assert client.application.container.claim_location_service.calls == []
