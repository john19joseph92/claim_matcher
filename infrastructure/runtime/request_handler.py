import json
import logging
import time
import traceback
from typing import Any


class RemoveCorsHeaders:
    def __init__(self, wsgi_app: Any) -> None:
        self._wsgi_app = wsgi_app

    def __call__(self, environ: dict[str, Any], start_response: Any) -> Any:
        def filter_headers(
            status: str,
            headers: list[tuple[str, str]],
            exc_info: Any = None,
        ) -> Any:
            safe_headers = [
                (name, value)
                for name, value in headers
                if not name.lower().startswith("access-control-")
            ]
            return start_response(status, safe_headers, exc_info)

        return self._wsgi_app(environ, filter_headers)


def handle_request(
    event: dict[str, Any],
    context: Any,
    adapter: Any,
    sns_client: Any,
    notification_topic_arn: str,
    logger: logging.Logger,
) -> dict[str, Any]:
    started_at = time.perf_counter()
    status_code = 500
    raw_path = event.get("rawPath", "/")
    route = raw_path if raw_path in {"/health", "/v1/locate", "/v1/address/search"} else "other"

    try:
        response = adapter(event, context)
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
        logger.error("request_failed", extra=error_details)

        try:
            sns_client.publish(
                TopicArn=notification_topic_arn,
                Subject="Claim Matcher backend error",
                Message=json.dumps(error_details),
            )
        except Exception as notification_error:
            logger.error(
                "error_notification_failed",
                extra={
                    "request_id": context.aws_request_id,
                    "error_type": type(notification_error).__name__,
                },
            )

        raise RuntimeError(f"Unhandled backend error ({error_type})") from None
    finally:
        logger.info(
            "request_completed",
            extra={
                "request_id": context.aws_request_id,
                "http_method": event.get("requestContext", {}).get("http", {}).get("method"),
                "route": route,
                "status_code": status_code,
                "duration_ms": round(
                    (time.perf_counter() - started_at) * 1000,
                    2,
                ),
            },
        )
