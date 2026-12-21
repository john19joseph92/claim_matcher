import asyncio
import json
import logging
import os
import shutil
import time
import traceback
from pathlib import Path
from typing import Any

import boto3
from asgiref.wsgi import WsgiToAsgi
from mangum import Mangum

from config.settings import settings


_SOURCE_DATABASE = Path(__file__).parent / "backend" / "data" / "nz_addresses.db"
_RUNTIME_DATABASE = Path("/tmp/nz_addresses.db")
_TEMP_DATABASE = Path("/tmp/nz_addresses.db.copying")

if not _SOURCE_DATABASE.is_file():
    raise FileNotFoundError(f"Required address database not found: {_SOURCE_DATABASE}")

if (
    not _RUNTIME_DATABASE.is_file()
    or _RUNTIME_DATABASE.stat().st_size != _SOURCE_DATABASE.stat().st_size
):
    _RUNTIME_DATABASE.unlink(missing_ok=True)
    _TEMP_DATABASE.unlink(missing_ok=True)
    shutil.copyfile(_SOURCE_DATABASE, _TEMP_DATABASE)
    if _TEMP_DATABASE.stat().st_size != _SOURCE_DATABASE.stat().st_size:
        raise OSError("Address database copy is incomplete")
    _TEMP_DATABASE.replace(_RUNTIME_DATABASE)

settings.DATABASE_PATH = _RUNTIME_DATABASE

from app import app  # noqa: E402


class RemoveCorsHeaders:
    def __init__(self, wsgi_app: Any) -> None:
        self._wsgi_app = wsgi_app

    def __call__(self, environ: dict[str, Any], start_response: Any) -> Any:
        def filter_headers(status: str, headers: list[tuple[str, str]], exc_info: Any = None) -> Any:
            safe_headers = [
                (name, value)
                for name, value in headers
                if not name.lower().startswith("access-control-")
            ]
            return start_response(status, safe_headers, exc_info)

        return self._wsgi_app(environ, filter_headers)


app.wsgi_app = RemoveCorsHeaders(app.wsgi_app)
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

_mangum_handler = Mangum(WsgiToAsgi(app), lifespan="off")
_logger = logging.getLogger(__name__)
_sns_client = boto3.client("sns")
_error_notification_topic_arn = os.environ["ERROR_NOTIFICATION_TOPIC_ARN"]


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    started_at = time.perf_counter()
    status_code = 500
    raw_path = event.get("rawPath", "/")
    route = raw_path if raw_path in {"/health", "/v1/locate", "/v1/address/search"} else "other"

    try:
        response = _mangum_handler(event, context)
        status_code = int(response["statusCode"])
        return response
    except Exception as error:
        error_type = type(error).__name__
        stack_trace = "".join(traceback.format_tb(error.__traceback__))
        error_details = {
            "request_id": context.aws_request_id,
            "route": route,
            "error_type": error_type,
            "traceback": stack_trace,
        }
        _logger.error("request_failed", extra=error_details)

        try:
            _sns_client.publish(
                TopicArn=_error_notification_topic_arn,
                Subject="Claim Matcher backend error",
                Message=json.dumps(error_details),
            )
        except Exception as notification_error:
            _logger.error(
                "error_notification_failed",
                extra={
                    "request_id": context.aws_request_id,
                    "error_type": type(notification_error).__name__,
                },
            )

        raise RuntimeError(f"Unhandled backend error ({error_type})") from None
    finally:
        _logger.info(
            "request_completed",
            extra={
                "request_id": context.aws_request_id,
                "http_method": event.get("requestContext", {}).get("http", {}).get("method"),
                "route": route,
                "status_code": status_code,
                "duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
            },
        )
