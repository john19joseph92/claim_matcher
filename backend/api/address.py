from flask import Blueprint, current_app, jsonify, request

from domain.models import AddressSuggestion


address_blueprint = Blueprint(
    "address",
    __name__,
    url_prefix="/v1/address",
)


def get_address_service():
    return current_app.container.address_service


@address_blueprint.get("/search")
def search_address():
    q = (
        request.args.get("q")
        or request.args.get("address")
        or ""
    ).strip()
    if len(q) < 3 or len(q) > 100:
        return jsonify(
            {
                "error": "Address text must be between 3 and 100 characters"
            }
        ), 400

    limit_value = request.args.get("limit", "10")
    try:
        limit = int(limit_value)
    except (TypeError, ValueError):
        return jsonify(
            {
                "error": "limit must be an integer"
            }
        ), 400

    if limit < 1 or limit > 20:
        return jsonify(
            {
                "error": "limit must be between 1 and 20"
            }
        ), 400

    suggestions = get_address_service().autocomplete(
        query=q,
        limit=limit,
    )

    return jsonify(
        {
            "results": [
                _map_address_suggestion(item)
                for item in suggestions
            ]
        }
    )


def _map_address_suggestion(
    suggestion: AddressSuggestion,
) -> dict:

    return {
        "id": suggestion.address_id,
        "address": suggestion.full_address,
        # "latitude": suggestion.latitude,
        # "longitude": suggestion.longitude,
    }
