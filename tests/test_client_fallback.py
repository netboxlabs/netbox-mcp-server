"""Tests for NetBoxRestClient fallback mechanism.

The fallback mechanism allows the client to try an alternative endpoint
when the primary endpoint returns 404. This is used for NetBox version
compatibility when endpoints move between API versions.
"""

from unittest.mock import MagicMock, patch

import httpx2
import pytest

from netbox_mcp_server.netbox_client import NetBoxRestClient


@pytest.fixture
def client():
    """Create a test client."""
    return NetBoxRestClient(
        url="https://netbox.example.com",
        token="test-token",
        verify_ssl=True,
    )


# ============================================================================
# Extra Headers
# ============================================================================


def _client_with_extra_headers(
    token: str | None, extra_headers: dict[str, str]
) -> tuple[NetBoxRestClient, list[httpx2.Request]]:
    """Return a client on a mock transport and the list its requests are recorded in."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    client = NetBoxRestClient(
        url="http://localhost:8444",
        token=token,
        session=httpx2.Client(transport=httpx2.MockTransport(handler)),
        extra_headers=extra_headers,
    )
    return client, seen


def test_extra_headers_are_sent_on_every_request():
    """A Host override and a gateway header both reach NetBox, with the token."""
    client, seen = _client_with_extra_headers(
        "test-token", {"Host": "netbox.example.com", "X-Gateway-Key": "k"}
    )
    client.get("status")
    headers = seen[0].headers
    assert headers["host"] == "netbox.example.com"
    assert headers["x-gateway-key"] == "k"
    assert headers["authorization"] == "Token test-token"


def test_extra_headers_apply_to_per_user_clients():
    """Clients made by with_token share the session, so they send the extras too."""
    base, seen = _client_with_extra_headers(None, {"Host": "netbox.example.com"})
    base.with_token("nbt_alice.secret").get("status")
    headers = seen[0].headers
    assert headers["host"] == "netbox.example.com"
    assert headers["authorization"] == "Bearer nbt_alice.secret"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("Accept", "text/html"),
        ("accept", "text/html"),
        ("aCcEpT", "text/html"),
        ("Content-Type", "text/plain"),
        ("content-type", "text/plain"),
        ("cOnTeNt-TyPe", "text/plain"),
    ],
)
def test_extra_headers_cannot_replace_json_headers(name: str, value: str) -> None:
    """The client's own JSON headers win regardless of extra header casing."""
    client, seen = _client_with_extra_headers(None, {name: value, "X-Gateway-Key": "k"})
    client.get("status")
    assert seen[0].headers.get_list("accept") == ["application/json"]
    assert seen[0].headers.get_list("content-type") == ["application/json"]
    assert seen[0].headers["x-gateway-key"] == "k"


# ============================================================================
# Fallback Trigger Conditions
# ============================================================================


def test_fallback_triggered_on_404_with_fallback_endpoint(client):
    """When primary returns 404 and fallback provided, should try fallback."""
    primary_response = MagicMock()
    primary_response.status_code = 404

    fallback_response = MagicMock()
    fallback_response.status_code = 200
    fallback_response.json.return_value = {"count": 1, "results": [{"id": 1}]}
    fallback_response.raise_for_status = MagicMock()

    with patch.object(client.session, "request") as mock_get:
        mock_get.side_effect = [primary_response, fallback_response]

        result = client.get(
            "core/object-types",
            params={"limit": 5},
            fallback_endpoint="extras/object-types",
        )

        assert mock_get.call_count == 2
        # Verify first call was to primary endpoint
        assert "core/object-types" in mock_get.call_args_list[0][0][1]
        # Verify second call was to fallback endpoint
        assert "extras/object-types" in mock_get.call_args_list[1][0][1]
        assert result == {"count": 1, "results": [{"id": 1}]}


def test_fallback_not_triggered_on_success(client):
    """When primary succeeds, fallback should never be called."""
    primary_response = MagicMock()
    primary_response.status_code = 200
    primary_response.json.return_value = {"count": 5, "results": []}
    primary_response.raise_for_status = MagicMock()

    with patch.object(client.session, "request") as mock_get:
        mock_get.return_value = primary_response

        result = client.get(
            "core/object-types",
            params={"limit": 5},
            fallback_endpoint="extras/object-types",
        )

        # Only one call should be made
        assert mock_get.call_count == 1
        assert result == {"count": 5, "results": []}


def test_fallback_not_triggered_on_non_404_error(client):
    """When primary returns 500/403/etc, should NOT try fallback."""
    primary_response = MagicMock()
    primary_response.status_code = 500
    primary_response.raise_for_status.side_effect = httpx2.HTTPStatusError(
        "Server error", request=MagicMock(), response=MagicMock()
    )

    with patch.object(client.session, "request") as mock_get:
        mock_get.return_value = primary_response

        with pytest.raises(httpx2.HTTPStatusError):
            client.get(
                "core/object-types",
                fallback_endpoint="extras/object-types",
            )

        # Only primary should be called, not fallback
        assert mock_get.call_count == 1


def test_fallback_not_triggered_on_403_forbidden(client):
    """When primary returns 403 Forbidden, should NOT try fallback."""
    primary_response = MagicMock()
    primary_response.status_code = 403
    primary_response.raise_for_status.side_effect = httpx2.HTTPStatusError(
        "Forbidden", request=MagicMock(), response=MagicMock()
    )

    with patch.object(client.session, "request") as mock_get:
        mock_get.return_value = primary_response

        with pytest.raises(httpx2.HTTPStatusError):
            client.get(
                "core/object-types",
                fallback_endpoint="extras/object-types",
            )

        assert mock_get.call_count == 1


def test_fallback_not_triggered_without_fallback_endpoint(client):
    """When no fallback provided, 404 should propagate immediately."""
    primary_response = MagicMock()
    primary_response.status_code = 404
    primary_response.raise_for_status.side_effect = httpx2.HTTPStatusError(
        "Not found", request=MagicMock(), response=MagicMock()
    )

    with patch.object(client.session, "request") as mock_get:
        mock_get.return_value = primary_response

        with pytest.raises(httpx2.HTTPStatusError):
            client.get("core/object-types", fallback_endpoint=None)

        assert mock_get.call_count == 1


def test_fallback_not_triggered_with_empty_fallback(client):
    """When fallback is empty string, should not trigger fallback."""
    primary_response = MagicMock()
    primary_response.status_code = 404
    primary_response.raise_for_status.side_effect = httpx2.HTTPStatusError(
        "Not found", request=MagicMock(), response=MagicMock()
    )

    with patch.object(client.session, "request") as mock_get:
        mock_get.return_value = primary_response

        with pytest.raises(httpx2.HTTPStatusError):
            client.get("core/object-types", fallback_endpoint="")

        # Empty string is falsy, so no fallback attempted
        assert mock_get.call_count == 1


# ============================================================================
# Fallback Error Handling
# ============================================================================


def test_fallback_error_propagates(client):
    """When fallback also fails, its error should propagate."""
    primary_response = MagicMock()
    primary_response.status_code = 404

    fallback_response = MagicMock()
    fallback_response.status_code = 500
    fallback_response.raise_for_status.side_effect = httpx2.HTTPStatusError(
        "Fallback failed", request=MagicMock(), response=MagicMock()
    )

    with patch.object(client.session, "request") as mock_get:
        mock_get.side_effect = [primary_response, fallback_response]

        with pytest.raises(httpx2.HTTPStatusError, match="Fallback failed"):
            client.get(
                "core/object-types",
                fallback_endpoint="extras/object-types",
            )

        assert mock_get.call_count == 2


def test_both_endpoints_404_propagates_fallback_error(client):
    """When both primary and fallback return 404, fallback 404 propagates."""
    primary_response = MagicMock()
    primary_response.status_code = 404

    fallback_response = MagicMock()
    fallback_response.status_code = 404
    fallback_response.raise_for_status.side_effect = httpx2.HTTPStatusError(
        "Not found", request=MagicMock(), response=MagicMock()
    )

    with patch.object(client.session, "request") as mock_get:
        mock_get.side_effect = [primary_response, fallback_response]

        with pytest.raises(httpx2.HTTPStatusError):
            client.get(
                "core/object-types",
                fallback_endpoint="extras/object-types",
            )

        assert mock_get.call_count == 2


# ============================================================================
# Parameter Passing
# ============================================================================


def test_fallback_preserves_params(client):
    """Fallback request should use same params as primary."""
    primary_response = MagicMock()
    primary_response.status_code = 404

    fallback_response = MagicMock()
    fallback_response.status_code = 200
    fallback_response.json.return_value = {"results": []}
    fallback_response.raise_for_status = MagicMock()

    with patch.object(client.session, "request") as mock_get:
        mock_get.side_effect = [primary_response, fallback_response]

        client.get(
            "core/object-types",
            params={"limit": 10, "name__ic": "test"},
            fallback_endpoint="extras/object-types",
        )

        # Both calls should have same params
        primary_params = mock_get.call_args_list[0][1]["params"]
        fallback_params = mock_get.call_args_list[1][1]["params"]
        assert primary_params == fallback_params == {"limit": 10, "name__ic": "test"}


def test_fallback_preserves_id_in_url(client):
    """When fetching by ID, fallback should include same ID."""
    primary_response = MagicMock()
    primary_response.status_code = 404

    fallback_response = MagicMock()
    fallback_response.status_code = 200
    fallback_response.json.return_value = {"id": 123, "name": "test"}
    fallback_response.raise_for_status = MagicMock()

    with patch.object(client.session, "request") as mock_get:
        mock_get.side_effect = [primary_response, fallback_response]

        client.get(
            "core/object-types",
            id=123,
            fallback_endpoint="extras/object-types",
        )

        # Both URLs should include the ID
        primary_url = mock_get.call_args_list[0][0][1]
        fallback_url = mock_get.call_args_list[1][0][1]
        assert "/123/" in primary_url
        assert "/123/" in fallback_url


# ============================================================================
# URL Construction
# ============================================================================


def test_fallback_builds_correct_url(client):
    """Fallback should build proper API URL."""
    primary_response = MagicMock()
    primary_response.status_code = 404

    fallback_response = MagicMock()
    fallback_response.status_code = 200
    fallback_response.json.return_value = {"results": []}
    fallback_response.raise_for_status = MagicMock()

    with patch.object(client.session, "request") as mock_get:
        mock_get.side_effect = [primary_response, fallback_response]

        client.get(
            "core/object-types",
            fallback_endpoint="extras/object-types",
        )

        fallback_url = mock_get.call_args_list[1][0][1]
        assert fallback_url == "https://netbox.example.com/api/extras/object-types/"
