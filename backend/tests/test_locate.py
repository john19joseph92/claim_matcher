from types import SimpleNamespace

from flask import Flask

from api.locate import locate_blueprint
from schemas.address_response import AddressResponse
from schemas.location_response import LocationResponse
from schemas.locate_response import LocateResponse
from schemas.zone_response import ZoneResponse, ZoneStatus


class FakeClaimLocationService:
    def locate(self, address):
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
    app.container = SimpleNamespace(
        claim_location_service=FakeClaimLocationService()
    )
    app.register_blueprint(locate_blueprint)
    return app


def test_locate_returns_camel_case_response():
    client = create_test_app().test_client()
    response = client.post(
        "/v1/locate",
        json={"address": "1 Queen Street, Auckland"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["requestId"] == "test-request"
    assert data["location"]["lat"] == -36.8468
    assert data["zone"]["status"] == "MATCHED"


def test_locate_rejects_invalid_address():
    client = create_test_app().test_client()
    response = client.post(
        "/v1/locate",
        json={"address": "no"},
    )

    assert response.status_code == 400
