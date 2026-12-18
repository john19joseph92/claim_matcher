from flask import Blueprint
from flask import jsonify

health_blueprint = Blueprint(
    "health",
    __name__,
)


@health_blueprint.get("/health")
def health():

    return jsonify(
        {
            "status": "healthy"
        }
    )
