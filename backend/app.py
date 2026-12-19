from flask import Flask

from config.settings import settings

from core.container import Container
from core.logger import configure_logger

from api import address
from api.health import health_blueprint
from api.locate import locate_blueprint


def create_app() -> Flask:

    configure_logger(
        settings.LOG_LEVEL
    )

    app = Flask(
        settings.APP_NAME
    )

    container = Container()

    app.container = container

    app.register_blueprint(
        health_blueprint
    )
    app.register_blueprint(
        address.address_blueprint
    )
    app.register_blueprint(
        locate_blueprint
    )

    return app


app = create_app()


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=settings.DEBUG,
    )
