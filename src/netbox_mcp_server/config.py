"""Configuration management for NetBox MCP Server."""

import logging
import logging.config
import re
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import AnyUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Centralized configuration for NetBox MCP Server.

    Configuration precedence: CLI > Environment > .env file > Defaults

    Environment variables should match field names (e.g., NETBOX_URL, TRANSPORT).
    """

    # ===== Core NetBox Settings =====
    netbox_url: AnyUrl
    """Base URL of the NetBox instance (e.g., https://netbox.example.com/)"""

    netbox_token: SecretStr | None = None
    """API token for NetBox authentication (treated as secret).

    Required unless token_passthrough is enabled.
    """

    token_passthrough: bool = False
    """Use each HTTP client's own NetBox token instead of a shared NETBOX_TOKEN.

    Clients send 'Authorization: Bearer <netbox token>'. The server checks the token
    against NetBox and makes every API call with it, so NetBox applies that user's
    permissions. Only valid with transport='http'.
    """

    netbox_extra_headers: dict[str, SecretStr] = Field(default_factory=dict)
    """Extra HTTP headers sent with every request to NetBox, as a JSON object.

    For deployments where NetBox sits behind a gateway or tunnel that needs its own
    headers, e.g. '{"Host": "netbox.example.com"}' when NETBOX_URL points at a local
    tunnel. Values are treated as secrets. Authorization cannot be set here.
    """

    # ===== Transport Settings =====
    transport: Literal["stdio", "http"] = "stdio"
    """MCP transport protocol to use (stdio for Claude Desktop, http for web clients)"""

    host: str = "127.0.0.1"
    """Host address to bind HTTP server (only used when transport='http')"""

    port: int = 8000
    """Port to bind HTTP server (only used when transport='http')"""

    cors_origins: list[str] = Field(
        default_factory=list,
        description="Browser origins allowed for HTTP CORS. Use * to allow any origin.",
    )

    mcp_auth_token: SecretStr | None = Field(
        default=None,
        description=(
            "Optional bearer token required on the HTTP transport endpoint. "
            "When set, requests to the MCP endpoint must send "
            "'Authorization: Bearer <token>'. Only applied when transport='http'."
        ),
    )
    """Optional bearer token protecting the HTTP transport endpoint (treated as secret)"""

    # ===== Plugin Discovery Settings =====
    enable_plugin_discovery: bool = False
    """Whether to auto-discover plugin object types from NetBox at startup"""

    # ===== Write Settings =====
    enable_write_tools: bool = False
    """Whether to register tools that change NetBox data (each write asks the user first)"""

    # ===== Security Settings =====
    verify_ssl: bool = True
    """Whether to verify SSL certificates when connecting to NetBox"""

    # ===== Observability Settings =====
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    """Logging verbosity level"""

    # ===== Pydantic Configuration =====
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",  # No prefix, use field names directly
        extra="ignore",  # Ignore unknown environment variables
        case_sensitive=False,  # Environment variables are case-insensitive
        # Validation errors would otherwise print the rejected input, which can
        # include NETBOX_TOKEN or header values.
        hide_input_in_errors=True,
    )

    # ===== Validators =====

    @field_validator("port")
    @classmethod
    def validate_port(cls, v: int) -> int:
        """Ensure port is in valid range."""
        if not (0 < v < 65536):
            raise ValueError(f"Port must be between 1 and 65535, got {v}")
        return v

    @field_validator("mcp_auth_token", mode="after")
    @classmethod
    def normalize_auth_token(cls, v: SecretStr | None) -> SecretStr | None:
        """Treat an empty or whitespace-only token as unset.

        A present-but-empty value (e.g. an unpopulated container secret
        rendering as MCP_AUTH_TOKEN=) would otherwise build a verifier that
        accepts an empty bearer while the server logs that auth is enabled.
        Normalizing to None here keeps every consumer in agreement.
        """
        if v is not None and not v.get_secret_value().strip():
            return None
        return v

    @field_validator("netbox_url")
    @classmethod
    def validate_netbox_url(cls, v: AnyUrl) -> AnyUrl:
        """Ensure the NetBox REST API URL uses HTTP or HTTPS and has a host."""
        if v.scheme not in ("http", "https") or not v.host:
            raise ValueError(
                "NETBOX_URL must use http or https and include a host "
                "(e.g., https://netbox.example.com/)"
            )
        return v

    @model_validator(mode="after")
    def validate_write_tools_authentication(self) -> "Settings":
        """Ensure write tools served over the network only serve authenticated clients."""
        if not self.enable_write_tools:
            return self

        match self.transport:
            case "http":
                client_authentications = [
                    self.mcp_auth_token is not None,
                    self.token_passthrough,
                ]
                if not any(client_authentications):
                    raise ValueError("Write tools require authentication over HTTP")
        return self

    @model_validator(mode="after")
    def validate_token_settings(self) -> "Settings":
        """Ensure exactly one way of getting NetBox tokens is configured."""
        if not self.token_passthrough:
            if self.netbox_token is None or not self.netbox_token.get_secret_value().strip():
                raise ValueError("netbox_token is required unless TOKEN_PASSTHROUGH is enabled")
            return self

        if self.transport != "http":
            raise ValueError("TOKEN_PASSTHROUGH requires TRANSPORT=http")
        # A shared token next to per-user tokens would be an easy way to leak
        # one user's access to everyone, so refuse it outright.
        if self.netbox_token is not None:
            raise ValueError("NETBOX_TOKEN must not be set when TOKEN_PASSTHROUGH is enabled")
        # Both use the Authorization header, so they cannot be combined.
        if self.mcp_auth_token is not None:
            raise ValueError("MCP_AUTH_TOKEN cannot be used with TOKEN_PASSTHROUGH")
        if self.enable_plugin_discovery:
            raise ValueError(
                "ENABLE_PLUGIN_DISCOVERY needs a shared NETBOX_TOKEN and cannot be used "
                "with TOKEN_PASSTHROUGH"
            )
        return self

    @field_validator("netbox_extra_headers")
    @classmethod
    def validate_netbox_extra_headers(cls, v: dict[str, SecretStr]) -> dict[str, SecretStr]:
        """Ensure extra headers are well formed and cannot replace NetBox authentication."""
        for name, value in v.items():
            # Messages name the header only: values may be gateway credentials.
            if not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_`|~-]+", name):
                raise ValueError(f"Invalid header name in NETBOX_EXTRA_HEADERS: {name!r}")
            if name.lower() == "authorization":
                raise ValueError(
                    "NETBOX_EXTRA_HEADERS cannot set Authorization; use NETBOX_TOKEN "
                    "or TOKEN_PASSTHROUGH"
                )
            # Printable ASCII and tab only, with no whitespace at either end:
            # anything else cannot be sent as a header.
            raw = value.get_secret_value()
            if raw != raw.strip() or re.search(r"[^\t\x20-\x7e]", raw):
                raise ValueError(
                    f"Header {name!r} in NETBOX_EXTRA_HEADERS has surrounding whitespace, "
                    "control or non-ASCII characters"
                )
        return v

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, v: list[str]) -> list[str]:
        """Ensure each CORS origin is a valid URL."""
        for origin in v:
            if origin == "*":
                continue
            parsed = urlparse(origin)
            if not parsed.scheme or not parsed.netloc:
                raise ValueError(
                    f"Invalid CORS_ORIGIN: {origin!r} (expected format: http://host:port)"
                )
        return v

    def get_effective_config_summary(self) -> dict:
        """
        Return a non-secret summary of effective configuration for logging.

        Returns:
            Dictionary with configuration values (secrets masked)
        """
        summary: dict[str, Any] = {
            "netbox_url": str(self.netbox_url),
            "netbox_token": "***REDACTED***" if self.netbox_token else None,
            "token_passthrough": self.token_passthrough,
            "netbox_extra_headers": sorted(self.netbox_extra_headers),  # names only
            "transport": self.transport,
            "verify_ssl": self.verify_ssl,
            "enable_plugin_discovery": self.enable_plugin_discovery,
            "enable_write_tools": self.enable_write_tools,
            "log_level": self.log_level,
        }
        if self.transport == "http":
            summary.update(
                {
                    "host": self.host,
                    "port": self.port,
                    "cors_origins": self.cors_origins,
                    "mcp_auth_token": "***REDACTED***" if self.mcp_auth_token else None,
                }
            )
        return summary


def configure_logging(
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
) -> None:
    """
    Configure structured logging using dictConfig.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    config: dict[str, Any] = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "console": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "console",
                "stream": "ext://sys.stderr",
            },
        },
        "loggers": {
            # Suppress noisy HTTP client logs unless DEBUG
            "urllib3": {
                "level": "WARNING" if log_level != "DEBUG" else "DEBUG",
            },
            "httpx2": {
                "level": "WARNING" if log_level != "DEBUG" else "DEBUG",
            },
        },
        "root": {
            "level": log_level,
            "handlers": ["console"],
        },
    }

    logging.config.dictConfig(config)
