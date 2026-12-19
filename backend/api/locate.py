from flask import Blueprint, current_app, jsonify, request


locate_blueprint = Blueprint(
    "locate",
    __name__,
    url_prefix="/v1",
)


@locate_blueprint.post("/locate")
def locate():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(
            {
                "error": "Request body must be valid JSON"
            }
        ), 400

    address = payload.get("address")
    if not isinstance(address, str):
        return jsonify(
            {
                "error": "address is required and must be a string"
            }
        ), 400

    address = address.strip()
    if len(address) < 5 or len(address) > 255:
        return jsonify(
            {
                "error": "address must be between 5 and 255 characters"
            }
        ), 400

    result = (
        current_app.container.claim_location_service.locate(
            address
        )
    )
    return jsonify(
        result.model_dump(
            by_alias=True,
        )
    )