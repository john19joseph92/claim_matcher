import asyncio
import logging
import os
import shutil
from pathlib import Path
from typing import Any

import boto3
from asgiref.wsgi import WsgiToAsgi
from mangum import Mangum

from config.settings import settings

from request_handler import RemoveCorsHeaders, handle_request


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
    return handle_request(
        event,
        context,
        _mangum_handler,
        _sns_client,
        _error_notification_topic_arn,
        _logger,
    )
