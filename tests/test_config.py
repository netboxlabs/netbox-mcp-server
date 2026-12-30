"""Tests for configuration management."""

import logging
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import SecretStr, ValidationError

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


@pytest.mark.parametrize("blank", ["", "   "])
@pytest.mark.parametrize("source", ["env", "cli"])
def test_startup_rejects_blank_netbox_token(blank: str, source: str, tmp_path: Path) -> None:
    """The CLI must reject a missing shared credential before starting transport."""
    command = [sys.executable, "-m", "netbox_mcp_server"]
    env = {"NETBOX_URL": "https://netbox.example.com/"}
    if source == "env":
        env["NETBOX_TOKEN"] = blank
    else:
        command.extend(["--netbox-token", blank])

    result = subprocess.run(  # noqa: S603 - controlled executable and arguments
        command,
        env=env,
        cwd=tmp_path,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 1
    assert "Configuration error:" in result.stderr
    assert "netbox_token is required" in result.stderr
    assert "Starting NetBox MCP Server" not in result.stderr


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


def test_write_tools_are_disabled_by_default():
    """Without ENABLE_WRITE_TOOLS, the write tools stay off."""
    with patch.dict(
        "os.environ",
        {"NETBOX_URL": "https://netbox.example.com/", "NETBOX_TOKEN": "tok"},
        clear=True,
    ):
        settings = Settings(_env_file=None)

    assert settings.enable_write_tools is False


def test_enable_write_tools_read_from_env():
    """ENABLE_WRITE_TOOLS env var turns on the write tools."""
    with patch.dict(
        "os.environ",
        {
            "NETBOX_URL": "https://netbox.example.com/",
            "NETBOX_TOKEN": "tok",
            "ENABLE_WRITE_TOOLS": "true",
        },
        clear=True,
    ):
        settings = Settings(_env_file=None)

    assert settings.enable_write_tools is True


def test_settings_requires_authentication_for_http_writes() -> None:
    with pytest.raises(ValidationError, match="Write tools require authentication over HTTP"):
        _settings_from_env(TRANSPORT="http", ENABLE_WRITE_TOOLS="true")


def test_settings_accepts_http_writes_with_mcp_auth_token() -> None:
    settings = _settings_from_env(
        TRANSPORT="http",
        ENABLE_WRITE_TOOLS="true",
        MCP_AUTH_TOKEN="secret",
    )

    assert settings.enable_write_tools is True
    assert settings.mcp_auth_token == SecretStr("secret")


def test_settings_accepts_http_writes_with_token_passthrough() -> None:
    with patch.dict("os.environ", {}, clear=True):
        settings = Settings(
            netbox_url="https://netbox.example.com/",
            transport="http",
            enable_write_tools=True,
            token_passthrough=True,
            _env_file=None,
        )

    assert settings.enable_write_tools is True
    assert settings.token_passthrough is True


def test_parse_cli_args_enable_write_tools(monkeypatch: pytest.MonkeyPatch):
    """--enable-write-tools maps to the enable_write_tools overlay key."""
    monkeypatch.setattr(sys, "argv", ["server.py", "--enable-write-tools"])

    assert parse_cli_args()["enable_write_tools"] is True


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


# ===== NETBOX_EXTRA_HEADERS =====

_BASE_ENV = {"NETBOX_URL": "https://netbox.example.com/", "NETBOX_TOKEN": "test-token"}


def _settings_from_env(**env: str) -> Settings:
    with patch.dict("os.environ", {**_BASE_ENV, **env}, clear=True):
        return Settings(_env_file=None)


def test_extra_headers_default_to_empty():
    assert _settings_from_env().netbox_extra_headers == {}


def test_extra_headers_parse_from_json_env():
    settings = _settings_from_env(
        NETBOX_EXTRA_HEADERS='{"Host": "netbox.example.com", "X-Gateway-Key": "s3cret"}'
    )
    headers = {k: v.get_secret_value() for k, v in settings.netbox_extra_headers.items()}
    assert headers == {"Host": "netbox.example.com", "X-Gateway-Key": "s3cret"}


def test_extra_headers_values_stay_out_of_config_summary():
    settings = _settings_from_env(NETBOX_EXTRA_HEADERS='{"X-Gateway-Key": "s3cret"}')
    summary = settings.get_effective_config_summary()
    assert summary["netbox_extra_headers"] == ["X-Gateway-Key"]
    assert "s3cret" not in repr(summary)
    assert "s3cret" not in repr(settings)


@pytest.mark.parametrize("name", ["Authorization", "authorization", "AUTHORIZATION"])
def test_extra_headers_cannot_set_authorization(name):
    with pytest.raises(ValidationError, match="cannot set Authorization") as error:
        _settings_from_env(NETBOX_EXTRA_HEADERS=f'{{"{name}": "Bearer s3cret"}}')
    assert "s3cret" not in str(error.value)


@pytest.mark.parametrize(
    "raw",
    [
        '{"Bad Name": "s3cret"}',
        '{"": "s3cret"}',
        '{"X-Key": "s3cret\\r\\nX-Evil: 1"}',
        '{"X-Key": "s3cr\u00e9t"}',
        '{"X-Key": "s3cret "}',
    ],
    ids=["space-in-name", "empty-name", "newline-in-value", "non-ascii-value", "trailing-space"],
)
def test_extra_headers_reject_malformed_headers_without_echoing_values(raw):
    with pytest.raises(ValidationError) as error:
        _settings_from_env(NETBOX_EXTRA_HEADERS=raw)
    assert "s3cret" not in str(error.value)


def test_extra_headers_invalid_json_fails_startup_without_echoing_value():
    with pytest.raises(Exception) as error:  # noqa: PT011 - pydantic-settings SettingsError
        _settings_from_env(NETBOX_EXTRA_HEADERS='{"X-Gateway-Key": "s3cret"')
    assert "s3cret" not in str(error.value)
