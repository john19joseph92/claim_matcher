from flask import Flask

from api.health import health_blueprint


def test_health_endpoint_returns_healthy_status():
    app = Flask(__name__)
    app.register_blueprint(health_blueprint)

    response = app.test_client().get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}
