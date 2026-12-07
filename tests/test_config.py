"""Tests for configuration management."""

import logging
import sys
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from netbox_mcp_server.config import Settings, configure_logging
from netbox_mcp_server.server import parse_cli_args


def test_settings_requires_netbox_url():
    """Test that Settings requires NETBOX_URL."""
    # Isolate from .env file by patching model_config
    with (
        patch.dict("os.environ", {}, clear=True),
        pytest.raises(ValidationError, match="netbox_url"),
    ):
        Settings(netbox_token="test-token", _env_file=None)


def test_settings_requires_netbox_token():
    """Test that Settings requires NETBOX_TOKEN."""
    # Isolate from .env file by patching model_config
    with (
        patch.dict("os.environ", {}, clear=True),
        pytest.raises(ValidationError, match="netbox_token"),
    ):
        Settings(netbox_url="https://netbox.example.com/", _env_file=None)


def test_settings_validates_url_format():
    """Test that invalid URLs are rejected."""

    with pytest.raises(ValidationError, match="Input should be a valid URL"):
        Settings(netbox_url="not-a-valid-url", netbox_token="test-token")


@pytest.mark.parametrize("scheme", ["ftp", "ws"])
def test_settings_rejects_non_http_netbox_urls(scheme: str) -> None:
    """Reject protocols the NetBox REST client cannot use."""
    with pytest.raises(ValidationError, match="must use http or https and include a host"):
        Settings(
            netbox_url=f"{scheme}://netbox.example.com/",
            netbox_token="test-token",
            _env_file=None,
        )


@pytest.mark.parametrize("scheme", ["http", "https"])
def test_settings_accepts_http_netbox_urls(scheme: str) -> None:
    """Preserve supported REST URLs, including deployment under a path."""
    url = f"{scheme}://netbox.example.com:8080/netbox/"
    settings = Settings(netbox_url=url, netbox_token="test-token", _env_file=None)
    assert str(settings.netbox_url) == url


def test_settings_validates_port_range():
    """Test that port must be in valid range."""

    with pytest.raises(ValidationError, match="port"):
        Settings(
            netbox_url="https://netbox.example.com/",
            netbox_token="test-token",
            port=99999,
        )


def test_settings_masks_secrets_in_summary():
    """Test that get_effective_config_summary masks secrets."""

    settings = Settings(netbox_url="https://netbox.example.com/", netbox_token="super-secret-token")

    summary = settings.get_effective_config_summary()

    assert summary["netbox_token"] == "***REDACTED***"
    assert "super-secret-token" not in str(summary)


# ===== MCP Auth Token Tests =====


def test_auth_token_read_from_env():
    """MCP_AUTH_TOKEN env var populates the secret field."""
    with patch.dict(
        "os.environ",
        {
            "NETBOX_URL": "https://netbox.example.com/",
            "NETBOX_TOKEN": "tok",
            "MCP_AUTH_TOKEN": "bearer-secret",
        },
        clear=True,
    ):
        settings = Settings(_env_file=None)

    assert settings.mcp_auth_token is not None
    assert settings.mcp_auth_token.get_secret_value() == "bearer-secret"


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_auth_token_normalized_to_none(blank):
    """Empty or whitespace-only tokens are treated as unset (guards fail-open)."""
    settings = Settings(
        netbox_url="https://netbox.example.com/",
        netbox_token="tok",
        mcp_auth_token=blank,
        _env_file=None,
    )

    assert settings.mcp_auth_token is None


def test_auth_token_masked_in_summary():
    """A configured auth token is redacted in the HTTP config summary."""
    settings = Settings(
        netbox_url="https://netbox.example.com/",
        netbox_token="tok",
        transport="http",
        mcp_auth_token="bearer-secret",
        _env_file=None,
    )

    summary = settings.get_effective_config_summary()

    assert summary["mcp_auth_token"] == "***REDACTED***"
    assert "bearer-secret" not in str(summary)


# ===== CLI Argument Parsing Tests =====


def test_parse_cli_args_multiple():
    """Test that multiple arguments are captured."""

    original_argv = sys.argv
    try:
        sys.argv = [
            "server.py",
            "--netbox-url",
            "https://test.example.com/",
            "--transport",
            "http",
            "--port",
            "9000",
            "--log-level",
            "DEBUG",
            "--no-verify-ssl",
        ]
        result = parse_cli_args()
        assert result["netbox_url"] == "https://test.example.com/"
        assert result["transport"] == "http"
        assert result["port"] == 9000
        assert result["log_level"] == "DEBUG"
        assert result["verify_ssl"] is False
    finally:
        sys.argv = original_argv


def test_parse_cli_args_mcp_auth_token():
    """--mcp-auth-token maps to the mcp_auth_token overlay key (typo guard)."""

    original_argv = sys.argv
    try:
        sys.argv = ["server.py", "--mcp-auth-token", "bearer-secret"]
        result = parse_cli_args()
        assert result["mcp_auth_token"] == "bearer-secret"
    finally:
        sys.argv = original_argv


# ===== Logging Configuration Tests =====


def test_configure_logging_suppresses_http_clients():
    """Test that HTTP client loggers are suppressed at INFO level."""

    configure_logging("INFO")

    urllib3_logger = logging.getLogger("urllib3")
    httpx_logger = logging.getLogger("httpx2")

    assert urllib3_logger.level == logging.WARNING
    assert httpx_logger.level == logging.WARNING


def test_configure_logging_shows_http_clients_at_debug():
    """Test that HTTP client loggers are shown at DEBUG level."""
    configure_logging("DEBUG")

    root_logger = logging.getLogger()
    urllib3_logger = logging.getLogger("urllib3")
    httpx_logger = logging.getLogger("httpx2")

    assert root_logger.level == logging.DEBUG
    assert urllib3_logger.level == logging.DEBUG
    assert httpx_logger.level == logging.DEBUG
