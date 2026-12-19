"""Deterministic response-contract checks against controlled loopback responses."""

from __future__ import annotations

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Iterator

import pytest

from api_client import PostsApiClient
from api_contract import assert_json_response


pytestmark = pytest.mark.transport


class ContractHandler(BaseHTTPRequestHandler):
    RESPONSES = {
        "/posts/1": (200, "application/json", b'{"userId":1,"id":1,"title":"t","body":"b"}'),
        "/posts/999": (404, "application/json", b"{}"),
        "/bad-json": (200, "application/json", b"{not-json"),
        "/empty": (200, "application/json", b""),
        "/wrong-type": (200, "text/plain", b'{"id":1}'),
        "/server-error": (503, "application/json", b'{"error":"unavailable"}'),
    }

    def do_GET(self) -> None:
        status, content_type, body = self.RESPONSES[self.path]
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


@contextmanager
def local_contract_api() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), ContractHandler)
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_local_success_and_expected_not_found_responses_follow_contract() -> None:
    with local_contract_api() as base_url, PostsApiClient(
        base_url=base_url, max_retries=0
    ) as client:
        post = assert_json_response(client.get_post(1))
        missing = assert_json_response(client.get_post(999), expected_status=404)

    assert post == {"userId": 1, "id": 1, "title": "t", "body": "b"}
    assert missing == {}


@pytest.mark.parametrize(
    ("path", "expected_status", "message"),
    [
        ("/server-error", 200, "Expected HTTP 200, received HTTP 503"),
        ("/wrong-type", 200, "Expected application/json Content-Type"),
        ("/bad-json", 200, "Expected a non-empty, valid JSON response body"),
        ("/empty", 200, "Expected a non-empty, valid JSON response body"),
    ],
)
def test_local_contract_regressions_fail_with_actionable_diagnostics(
    path: str, expected_status: int, message: str
) -> None:
    with local_contract_api() as base_url, PostsApiClient(
        base_url=base_url, max_retries=0
    ) as client:
        response = client.session.get(f"{base_url}{path}", timeout=client.timeout)

    with pytest.raises(AssertionError, match=message):
        assert_json_response(response, expected_status=expected_status)
