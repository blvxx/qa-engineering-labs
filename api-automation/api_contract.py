"""Small response assertions shared by live and deterministic API checks."""

from __future__ import annotations

from typing import Any

from requests import Response


def assert_json_response(response: Response, expected_status: int = 200) -> Any:
    """Assert status, JSON media type and a parseable JSON response body."""
    assert response.status_code == expected_status, (
        f"Expected HTTP {expected_status}, received HTTP {response.status_code}"
    )
    content_type = response.headers.get("Content-Type", "")
    assert "application/json" in content_type.lower(), (
        f"Expected application/json Content-Type, received {content_type!r}"
    )
    try:
        return response.json()
    except ValueError as error:
        raise AssertionError("Expected a non-empty, valid JSON response body") from error
