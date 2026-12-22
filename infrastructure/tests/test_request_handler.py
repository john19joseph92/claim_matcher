import json
import logging
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from runtime.request_handler import RemoveCorsHeaders, handle_request


@pytest.mark.parametrize(
    ("raw_path", "expected_route"),
    [
        ("/health", "/health"),
        ("/v1/locate", "/v1/locate"),
        ("/v1/address/search", "/v1/address/search"),
        ("/unknown", "other"),
    ],
)
def test_successful_request_returns_adapter_response_and_logs_route(
    raw_path,
    expected_route,
):
    event = {
        "rawPath": raw_path,
        "requestContext": {"http": {"method": "POST"}},
    }
    context = SimpleNamespace(aws_request_id="request-1")
    response = {"statusCode": "201", "body": "created"}
    adapter = Mock(return_value=response)
    sns = Mock()
    logger = Mock(spec=logging.Logger)

    result = handle_request(
        event,
        context,
        adapter,
        sns,
        "topic-arn",
        logger,
    )

    assert result is response
    adapter.assert_called_once_with(event, context)
    sns.publish.assert_not_called()
    logged = logger.info.call_args.kwargs["extra"]
    assert logged["request_id"] == "request-1"
    assert logged["route"] == expected_route
    assert logged["status_code"] == 201
    assert logged["http_method"] == "POST"
    assert logged["duration_ms"] >= 0


def test_failed_request_publishes_details_and_reraises_as_runtime_error():
    event = {"rawPath": "/v1/locate"}
    context = SimpleNamespace(aws_request_id="request-2")
    adapter = Mock(side_effect=ValueError("private detail"))
    sns = Mock()
    logger = Mock(spec=logging.Logger)

    with pytest.raises(
        RuntimeError,
        match="Unhandled backend error \\(ValueError\\)",
    ):
        handle_request(
            event,
            context,
            adapter,
            sns,
            "topic-arn",
            logger,
        )

    logger.error.assert_called_once()
    assert logger.error.call_args.args[0] == "request_failed"
    details = logger.error.call_args.kwargs["extra"]
    assert details["request_id"] == "request-2"
    assert details["route"] == "/v1/locate"
    assert details["error_type"] == "ValueError"
    assert "private detail" not in details["traceback"]
    notification = sns.publish.call_args.kwargs
    assert notification["TopicArn"] == "topic-arn"
    assert notification["Subject"] == "Claim Matcher backend error"
    assert json.loads(notification["Message"]) == details
    assert logger.info.call_args.kwargs["extra"]["status_code"] == 500


def test_notification_failure_is_logged_without_masking_request_error():
    event = {"rawPath": "/unknown"}
    context = SimpleNamespace(aws_request_id="request-3")
    adapter = Mock(side_effect=LookupError("failed"))
    sns = Mock()
    sns.publish.side_effect = RuntimeError("SNS unavailable")
    logger = Mock(spec=logging.Logger)

    with pytest.raises(
        RuntimeError,
        match="Unhandled backend error \\(LookupError\\)",
    ):
        handle_request(
            event,
            context,
            adapter,
            sns,
            "topic-arn",
            logger,
        )

    assert [call.args[0] for call in logger.error.call_args_list] == [
        "request_failed",
        "error_notification_failed",
    ]
    assert logger.error.call_args_list[1].kwargs["extra"] == {
        "request_id": "request-3",
        "error_type": "RuntimeError",
    }


def test_cors_wrapper_removes_access_control_headers_case_insensitively():
    captured = {}

    def wsgi_app(environ, start_response):
        start_response(
            "200 OK",
            [
                ("Content-Type", "application/json"),
                ("Access-Control-Allow-Origin", "*"),
                ("access-control-allow-credentials", "true"),
            ],
        )
        return [b"ok"]

    def start_response(status, headers, exc_info=None):
        captured["status"] = status
        captured["headers"] = headers
        captured["exc_info"] = exc_info

    response = RemoveCorsHeaders(wsgi_app)({}, start_response)

    assert response == [b"ok"]
    assert captured == {
        "status": "200 OK",
        "headers": [("Content-Type", "application/json")],
        "exc_info": None,
    }
