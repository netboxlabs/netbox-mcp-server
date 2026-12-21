import argparse
import asyncio
import difflib
import hashlib
import hmac
import ipaddress
import json
import logging
import re
import sys
import time
from itertools import islice
from typing import Annotated, Any, Literal
from urllib.parse import urlparse, urlsplit

import httpx2
import mcp_types
from fastmcp import Context, FastMCP
from fastmcp.dependencies import Depends
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken, TokenVerifier
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.elicitation import (
    AcceptedElicitation,
    CancelledElicitation,
    DeclinedElicitation,
    handle_elicit_accept,
    parse_elicit_response_type,
)
from mcp_types.version import HANDSHAKE_PROTOCOL_VERSIONS, MODERN_PROTOCOL_VERSIONS
from pydantic import Field, SecretStr
from starlette.authentication import AuthenticationError
from starlette.middleware import Middleware
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import HTTPConnection
from starlette.responses import JSONResponse, Response

from netbox_mcp_server.config import Settings, configure_logging
from netbox_mcp_server.netbox_client import NetBoxRestClient
from netbox_mcp_server.netbox_types import NETBOX_OBJECT_TYPES
from netbox_mcp_server.policy import PolicyViolationError, WritePolicy


def parse_cli_args() -> dict[str, Any]:
    """
    Parse command-line arguments for configuration overrides.

    Returns:
        dict of configuration overrides (only includes explicitly set values)
    """
    parser = argparse.ArgumentParser(
        description="NetBox MCP Server - Model Context Protocol server for NetBox",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # Core NetBox settings
    parser.add_argument(
        "--netbox-url",
        type=str,
        help="Base URL of the NetBox instance (e.g., https://netbox.example.com/)",
    )
    parser.add_argument(
        "--netbox-token",
        type=str,
        help="API token for NetBox authentication",
    )

    # Transport settings
    parser.add_argument(
        "--transport",
        type=str,
        choices=["stdio", "http"],
        help="MCP transport protocol (default: stdio)",
    )
    parser.add_argument(
        "--host",
        type=str,
        help="Host address for HTTP server (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        help="Port for HTTP server (default: 8000)",
    )
    parser.add_argument(
        "--cors-origins",
        action="append",
        help="CORS origins (repeat flag). Use * to allow any origin (default: none)",
    )
    parser.add_argument(
        "--token-passthrough",
        action="store_true",
        default=None,
        dest="token_passthrough",
        help=(
            "Use each HTTP client's own NetBox token (sent as 'Authorization: Bearer "
            "<token>') instead of a shared NETBOX_TOKEN (default: off)"
        ),
    )
    parser.add_argument(
        "--mcp-auth-token",
        type=str,
        help=(
            "Bearer token required on the HTTP transport endpoint "
            "(prefer the MCP_AUTH_TOKEN env var; default: none)"
        ),
    )

    # Security settings
    ssl_group = parser.add_mutually_exclusive_group()
    ssl_group.add_argument(
        "--verify-ssl",
        action="store_true",
        dest="verify_ssl",
        default=None,
        help="Verify SSL certificates (default)",
    )
    ssl_group.add_argument(
        "--no-verify-ssl",
        action="store_false",
        dest="verify_ssl",
        help="Disable SSL certificate verification (not recommended)",
    )

    # Plugin discovery settings
    parser.add_argument(
        "--enable-plugin-discovery",
        action="store_true",
        default=None,
        dest="enable_plugin_discovery",
        help="Auto-discover plugin object types from NetBox at startup",
    )

    # Write settings
    parser.add_argument(
        "--enable-write-tools",
        action="store_true",
        default=None,
        dest="enable_write_tools",
        help="Register tools that change NetBox data (each write asks the user first)",
    )

    # Observability settings
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging verbosity level (default: INFO)",
    )

    args: argparse.Namespace = parser.parse_args()

    overlay: dict[str, Any] = {}
    if args.netbox_url is not None:
        overlay["netbox_url"] = args.netbox_url
    if args.netbox_token is not None:
        overlay["netbox_token"] = args.netbox_token
    if args.transport is not None:
        overlay["transport"] = args.transport
    if args.host is not None:
        overlay["host"] = args.host
    if args.port is not None:
        overlay["port"] = args.port
    if args.cors_origins is not None:
        overlay["cors_origins"] = args.cors_origins
    if args.mcp_auth_token is not None:
        overlay["mcp_auth_token"] = args.mcp_auth_token
    if args.token_passthrough is not None:
        overlay["token_passthrough"] = args.token_passthrough
    if args.verify_ssl is not None:
        overlay["verify_ssl"] = args.verify_ssl
    if args.enable_plugin_discovery is not None:
        overlay["enable_plugin_discovery"] = args.enable_plugin_discovery
    if args.enable_write_tools is not None:
        overlay["enable_write_tools"] = args.enable_write_tools
    if args.log_level is not None:
        overlay["log_level"] = args.log_level

    return overlay


class BearerTokenVerifier(TokenVerifier):
    """Constant-time single-secret bearer check for the HTTP transport.

    This is a FastMCP Resource Server verifier: it only validates an incoming
    'Authorization: Bearer <token>' against one configured secret and issues no
    tokens itself. FastMCP mounts its own auth middleware around this, returning
    401 (+ WWW-Authenticate) for unauthenticated requests to the MCP endpoint.
    """

    def __init__(self, secret: str) -> None:
        super().__init__()
        # Digest, not raw secret: lets verify_token compare in constant time.
        self._secret_digest = hashlib.sha256(secret.encode("utf-8")).digest()

    async def verify_token(self, token: str) -> AccessToken | None:
        """Return an AccessToken for a matching bearer, or None to reject."""
        if not token:
            return None
        # Hash both sides: compare_digest raises TypeError on a non-ASCII str, and
        # the bearer is attacker-controlled (header bytes decode as latin-1).
        token_digest = hashlib.sha256(token.encode("utf-8", "surrogatepass")).digest()
        if not hmac.compare_digest(token_digest, self._secret_digest):
            return None
        return AccessToken(token=token, client_id="netbox-mcp-server", scopes=[])


def build_http_auth(token: SecretStr | None) -> TokenVerifier | None:
    """
    Build the HTTP transport auth provider from an optional bearer token.

    Returns a verifier that makes FastMCP reject unauthenticated requests to the
    MCP endpoint with 401, or None when no token is configured. Empty or
    whitespace-only values are normalized to None upstream in Settings, so a
    non-None token here is always a real secret.

    Args:
        token: Optional bearer token to require on the HTTP transport endpoint

    Returns:
        A TokenVerifier requiring the token, or None when no token is set
    """
    if token is None:
        return None
    return BearerTokenVerifier(token.get_secret_value())


# How long NetBox's answer for an accepted passthrough token is remembered
TOKEN_CACHE_SECONDS = 60.0

# Printable ASCII without spaces; covers v1 (40 chars) and v2 (nbt_<key>.<token>) tokens
_TOKEN_PATTERN = re.compile(r"[\x21-\x7e]{1,256}")


class NetBoxUnavailableError(AuthenticationError):
    """NetBox could not be reached to check a passthrough token."""


def _netbox_unavailable_response(conn: HTTPConnection, exc: AuthenticationError) -> Response:
    """Answer 503 instead of 401 so clients do not discard a token that may be fine."""
    return JSONResponse(
        {"error": "temporarily_unavailable", "error_description": str(exc)},
        status_code=503,
        headers={"Retry-After": "5"},
    )


def passthrough_warnings(settings: Settings) -> list[str]:
    """
    Return warnings for passthrough setups that would expose users' NetBox tokens.

    Args:
        settings: The effective server settings

    Returns:
        Warning messages, empty when the setup looks safe
    """
    warnings = []
    url = urlparse(str(settings.netbox_url))
    host = url.hostname or ""
    try:
        loopback = host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback = False
    if url.scheme == "http" and not loopback:
        warnings.append("NETBOX_URL uses plain HTTP: every user's NetBox token is sent unencrypted")
    if not settings.verify_ssl:
        warnings.append(
            "VERIFY_SSL is off: anyone able to intercept traffic to NetBox can read users' tokens"
        )
    return warnings


class NetBoxTokenVerifier(TokenVerifier):
    """Accept a bearer only if NetBox accepts it as an API token.

    Used in token passthrough mode. The bearer is the caller's own NetBox token,
    checked against NetBox (authentication-check, or users/config on NetBox < 4.5).
    Tool calls then use the same token, so NetBox applies that user's permissions to
    every request.

    Accepted tokens are cached for TOKEN_CACHE_SECONDS to avoid an extra NetBox call per
    MCP request. A token revoked within that window still passes this check, but
    NetBox rejects the tool calls made with it, so no access is gained.

    If NetBox cannot be reached, the request gets 503 rather than 401.
    """

    def __init__(self, client: NetBoxRestClient) -> None:
        super().__init__()
        self._client = client
        # sha256(token) -> (expires at, access token); hashed keys avoid holding raw tokens.
        self._cache: dict[bytes, tuple[float, AccessToken]] = {}

    def get_middleware(self) -> list:
        """Use FastMCP's auth middleware, but answer 503 when NetBox is unreachable."""
        return [
            Middleware(m.cls, *m.args, **m.kwargs, on_error=_netbox_unavailable_response)
            if m.cls is AuthenticationMiddleware
            else m
            for m in super().get_middleware()
        ]

    async def verify_token(self, token: str) -> AccessToken | None:
        """
        Return an AccessToken naming the NetBox user, or None to reject.

        Raises:
            NetBoxUnavailableError: If NetBox is unreachable or failing
        """
        # The bearer is attacker-controlled; only send NetBox something that could
        # be a token, so garbage costs no NetBox call and is never put in a header.
        if not _TOKEN_PATTERN.fullmatch(token):
            return None

        key = hashlib.sha256(token.encode()).digest()
        now = time.monotonic()
        cached = self._cache.get(key)
        if cached and cached[0] > now:
            return cached[1]

        logger = logging.getLogger(__name__)
        try:
            # users/config also requires a valid token, but has no username;
            # it covers NetBox < 4.5, which lacks authentication-check.
            user = await asyncio.to_thread(
                self._client.with_token(token).get,
                "authentication-check",
                fallback_endpoint="users/config",
            )
        except httpx2.HTTPStatusError as e:
            status = e.response.status_code
            if status == 429 or status >= 500:
                logger.warning(f"NetBox token check failed with HTTP {status}")
                raise NetBoxUnavailableError(f"NetBox returned HTTP {status}") from e
            if status not in (401, 403):
                logger.warning(f"NetBox token check failed with HTTP {status}")
            return None
        except httpx2.HTTPError as e:
            logger.warning(f"NetBox token check failed: {e!r}")
            raise NetBoxUnavailableError("NetBox could not be reached") from e

        username = user.get("username", "unknown")
        # MCP binds each session to (client_id, subject), so the subject must be
        # unique per user. users/config has no user ID; fall back to the token hash.
        if "id" in user:
            subject = f"netbox-user:{user['id']}"
        else:
            subject = f"netbox-token:{hashlib.sha256(token.encode()).hexdigest()}"
        access_token = AccessToken(
            token=token,
            client_id=username,
            subject=subject,
            scopes=[],
            claims={"netbox_user": username},
        )
        # Drop expired entries so the cache cannot grow without bound
        self._cache = {k: v for k, v in self._cache.items() if v[0] > now}
        self._cache[key] = (now + TOKEN_CACHE_SECONDS, access_token)
        return access_token


# Default object types for global search
DEFAULT_SEARCH_TYPES = [
    "dcim.device",  # Most common search target
    "dcim.site",  # Site names frequently searched
    "ipam.ipaddress",  # IP searches very common
    "dcim.interface",  # Interface names/descriptions
    "dcim.rack",  # Rack identifiers
    "ipam.vlan",  # VLAN names/IDs
    "circuits.circuit",  # Circuit identifiers
    "virtualization.virtualmachine",  # VM names
]

mcp = FastMCP("NetBox")
mcp.disable(tags={"write"})
netbox: NetBoxRestClient | None = None
token_passthrough = False


def get_netbox_client() -> NetBoxRestClient:
    """
    Return the NetBox client to use for the current tool call.

    In token passthrough mode this is a client using the caller's own NetBox token,
    so NetBox applies that user's permissions. Otherwise it is the shared client.

    Raises:
        PermissionError: In passthrough mode, if the request carries no token
        RuntimeError: If called before main() has created the client
    """
    if netbox is None:
        raise RuntimeError("NetBox client is not initialized")
    if not token_passthrough:
        return netbox
    access_token = get_access_token()
    if access_token is None:
        raise PermissionError("No NetBox token on this request")
    return netbox.with_token(access_token.token)


def validate_filters(filters: dict) -> None:
    """
    Validate that filters don't use unsupported lookup suffixes or multi-hop
    relationship traversal.

    NetBox API does not support:
    - __in suffix (pass a list as the field value instead: {'id': [1, 2, 3]})
    - nested relationship queries like device__site_id or interface__device__site

    Valid patterns:
    - Direct field filters: site_id, name, status
    - List values for multi-value filters: {'site_id': [1, 2]}
    - Lookup expressions supported by the target NetBox field: name__ic, id__gt

    Args:
        filters: Dictionary of filter parameters

    Raises:
        ValueError: If filter uses an unsupported lookup suffix or multi-hop
                    relationship traversal
    """
    valid_suffixes = {
        "n",
        "ic",
        "nic",
        "isw",
        "nisw",
        "iew",
        "niew",
        "ie",
        "nie",
        "empty",
        "regex",
        "iregex",
        "lt",
        "lte",
        "gt",
        "gte",
    }

    for filter_name in filters:
        # Skip special parameters
        if filter_name in ("limit", "offset", "fields", "q"):
            continue

        if "__" not in filter_name:
            continue

        parts = filter_name.split("__")

        if len(parts) == 2 and parts[-1] == "in":
            base = parts[0]
            raise ValueError(
                f"Invalid filter '{filter_name}': '__in' lookup suffix is not "
                "supported and may be silently ignored by NetBox. "
                f"Pass a list to the field directly instead: {{'{base}': [1, 2, 3]}}"
            )

        # Allow field__suffix pattern (e.g., name__ic, id__gt)
        if len(parts) == 2 and parts[-1] in valid_suffixes:
            continue
        # Block multi-hop patterns and invalid suffixes
        if len(parts) >= 2:
            raise ValueError(
                f"Invalid filter '{filter_name}': Multi-hop relationship "
                f"traversal or invalid lookup suffix not supported. Use direct field filters like "
                f"'site_id' or two-step queries."
            )


@mcp.tool(
    annotations={"readOnlyHint": True},
    description="""
    Get objects from NetBox based on their type and filters

    Args:
        object_type: String representing the NetBox object type (e.g. "dcim.device", "ipam.ipaddress")
        filters: dict of filters to apply to the API call based on the NetBox API filtering options

                FILTER RULES:
                Valid: Direct fields like {'site_id': 1, 'name': 'router', 'status': 'active'}
                Valid: Field-supported lookups like {'name__ic': 'switch', 'vid__gte': 100}
                Invalid: Multi-hop like {'device__site_id': 1} - NOT supported

                Lookup suffixes: n, ic, nic, isw, nisw, iew, niew, ie, nie,
                                 empty, regex, iregex, lt, lte, gt, gte
                Lookup support is field-specific. NetBox may silently ignore unsupported
                lookups and return overly broad results. The '__in' suffix is not supported
                and is rejected by this tool. For multiple values, pass a list as the field
                value directly: {'vminterface_id': [621493, 631527]} or {'id': [1, 2, 3]}.

                Two-step pattern for cross-relationship queries:
                  sites = netbox_get_objects('dcim.site', {'name': 'NYC'})
                  netbox_get_objects('dcim.device', {'site_id': sites['results'][0]['id']})

                Exact IP or MAC lookups (an address without a mask matches any mask):
                  netbox_get_objects('ipam.ipaddress', {'address': '10.0.0.1'})
                  netbox_get_objects('dcim.interface', {'mac_address': '00:1a:2b:3c:4d:5e'})

        fields: Optional list of specific fields to return
                **IMPORTANT: ALWAYS USE THIS PARAMETER TO MINIMIZE TOKEN USAGE**
                Field filtering significantly reduces response payload and is critical for performance.

                - None or [] = returns all fields (NOT RECOMMENDED - use only when you need complete objects)
                - ['id', 'name'] = returns only specified fields (RECOMMENDED)

                Examples:
                - For counting: ['id'] (minimal payload)
                - For listings: ['id', 'name', 'status']
                - For IP addresses: ['address', 'dns_name', 'description']

                Uses NetBox's native field filtering via ?fields= parameter.
                **Always specify only the fields you actually need.**

        brief: returns only a minimal representation of each object in the response.
               This is useful when you need only a list of available objects without any related data.

        limit: Maximum results to return (default 5, max 100)
               Start with default, increase only if needed

        offset: Skip this many results for pagination (default 0)
                Example: offset=0 (page 1), offset=5 (page 2), offset=10 (page 3)

        ordering: Fields used to determine sort order of results.
                  Field names may be prefixed with '-' to invert the sort order.
                  Multiple fields may be specified with a list of strings.

                  Examples:
                  - 'name' (alphabetical by name)
                  - '-id' (ordered by ID descending)
                  - ['facility', '-name'] (by facility, then by name descending)
                  - None, '' or [] (default NetBox ordering)


    Returns:
        Paginated response dict with the following structure:
            - count: Total number of objects matching the query
                     ALWAYS REFER TO THIS FIELD FOR THE TOTAL NUMBER OF OBJECTS MATCHING THE QUERY
            - next: URL to next page (or null if no more pages)
                    ALWAYS REFER TO THIS FIELD FOR THE NEXT PAGE OF RESULTS
            - previous: URL to previous page (or null if on first page)
                        ALWAYS REFER TO THIS FIELD FOR THE PREVIOUS PAGE OF RESULTS
            - results: Array of objects for this page
                       ALWAYS REFER TO THIS FIELD FOR THE OBJECTS ON THIS PAGE

    ENSURE YOU ARE AWARE THE RESULTS ARE PAGINATED BEFORE PROVIDING RESPONSE TO THE USER.

    Valid object_type values:

    """
    + "\n".join(f"- {t}" for t in sorted(NETBOX_OBJECT_TYPES.keys()))
    + """

    See NetBox API documentation for filtering options for each object type.
    """,
)
def netbox_get_objects(
    object_type: str,
    filters: dict,
    fields: list[str] | None = None,
    brief: bool = False,
    limit: Annotated[int, Field(default=5, ge=1, le=100)] = 5,
    offset: Annotated[int, Field(default=0, ge=0)] = 0,
    ordering: str | list[str] | None = None,
):
    """
    Get objects from NetBox based on their type and filters
    """
    # Validate object_type exists in mapping
    if object_type not in NETBOX_OBJECT_TYPES:
        valid_types = "\n".join(f"- {t}" for t in sorted(NETBOX_OBJECT_TYPES.keys()))
        raise ValueError(f"Invalid object_type. Must be one of:\n{valid_types}")

    # Validate filter patterns
    validate_filters(filters)

    # Get API endpoint and fallback from mapping
    endpoint, fallback = _get_endpoint_info(object_type)

    # Build params with pagination (parameters override filters dict)
    params = filters.copy()
    params["limit"] = limit
    params["offset"] = offset

    if fields:
        params["fields"] = ",".join(fields)

    if brief:
        params["brief"] = "1"

    if ordering:
        if isinstance(ordering, list):
            ordering = ",".join(ordering)
        if ordering.strip() != "":
            params["ordering"] = ordering

    # Make API call
    return get_netbox_client().get(endpoint, params=params, fallback_endpoint=fallback)


@mcp.tool(annotations={"readOnlyHint": True})
def netbox_get_object_by_id(
    object_type: str,
    object_id: int,
    fields: list[str] | None = None,
    brief: bool = False,
):
    """
    Get detailed information about a specific NetBox object by its ID.

    Args:
        object_type: String representing the NetBox object type (e.g. "dcim.device", "ipam.ipaddress")
        object_id: The numeric ID of the object
        fields: Optional list of specific fields to return
                **IMPORTANT: ALWAYS USE THIS PARAMETER TO MINIMIZE TOKEN USAGE**
                Field filtering reduces response payload by 80-90% and is critical for performance.

                - None or [] = returns all fields (NOT RECOMMENDED - use only when you need complete objects)
                - ['id', 'name'] = returns only specified fields (RECOMMENDED)

                Examples:
                - For basic info: ['id', 'name', 'status']
                - For devices: ['id', 'name', 'status', 'site']
                - For IP addresses: ['address', 'dns_name', 'vrf', 'status']

                Uses NetBox's native field filtering via ?fields= parameter.
                **Always specify only the fields you actually need.**
        brief: returns only a minimal representation of the object in the response.
               This is useful when you need only a summary of the object without any related data.

    Returns:
        Object dict (complete or with only requested fields based on fields parameter)
    """
    # Validate object_type exists in mapping
    if object_type not in NETBOX_OBJECT_TYPES:
        valid_types = "\n".join(f"- {t}" for t in sorted(NETBOX_OBJECT_TYPES.keys()))
        raise ValueError(f"Invalid object_type. Must be one of:\n{valid_types}")

    # Get API endpoint and fallback from mapping
    endpoint, fallback = _get_endpoint_info(object_type)
    full_endpoint = f"{endpoint}/{object_id}"
    full_fallback = f"{fallback}/{object_id}" if fallback else None

    params = {}
    if fields:
        params["fields"] = ",".join(fields)

    if brief:
        params["brief"] = "1"

    return get_netbox_client().get(full_endpoint, params=params, fallback_endpoint=full_fallback)


@mcp.tool(annotations={"readOnlyHint": True})
def netbox_get_changelogs(filters: dict):
    """
    Get object change records (changelogs) from NetBox based on filters.

    Filtering options include:
    - user_id: Filter by user ID who made the change
    - user: Filter by username who made the change
    - changed_object_type_id: Filter by numeric ContentType ID (use the ID from your NetBox instance)
                              Note: This expects a numeric ID, not an object type string
    - changed_object_id: Filter by ID of the changed object
    - object_repr: Filter by object representation (usually contains object name)
    - action: Filter by action type (create, update, delete)
    - time_before: Filter for changes made before a given time (ISO 8601 format)
    - time_after: Filter for changes made after a given time (ISO 8601 format)
    - q: Case-insensitive search of the username and object representation, and of the change message on versions that record one

    Example filters:
    To find changes with a given object ID across object types:
    {"changed_object_id": 123}

    To find changes by exact object representation:
    {"object_repr": "router-01"}

    To find deletions since a given UTC timestamp:
    {"action": "delete", "time_after": "2023-01-01T00:00:00Z"}

    The result is a paginated response dict with the following structure:
    - count: Total number of changelog entries matching the query
             ALWAYS REFER TO THIS FIELD FOR THE TOTAL NUMBER OF CHANGELOG ENTRIES MATCHING THE QUERY
    - next: URL to next page (or null if no more pages)
            ALWAYS REFER TO THIS FIELD FOR THE NEXT PAGE OF RESULTS
    - previous: URL to previous page (or null if on first page)
                ALWAYS REFER TO THIS FIELD FOR THE PREVIOUS PAGE OF RESULTS
    - results: Array of changelog entries for this page
               ALWAYS REFER TO THIS FIELD FOR THE CHANGELOG ENTRIES ON THIS PAGE

    Common changelog response fields include:
    - id: The unique identifier of the changelog entry
    - user: The user who made the change
    - user_name: The username of the user who made the change
    - request_id: The unique identifier of the request that made the change
    - action: An object with `value` (`create`, `update` or `delete`) and a display `label`
    - changed_object_type: The type of object that was changed
    - changed_object_id: The ID of the object that was changed
    - object_repr: On versions that expose it, the string representation of the changed object
    - prechange_data: The object's data before the change (null for creations)
    - postchange_data: The object's data after the change (null for deletions)
    - time: The timestamp when the change was made

    Args:
        filters: dict of filters to apply to the API call based on the NetBox API filtering options
    """
    validate_filters(filters)
    endpoint = "core/object-changes"

    # Make API call
    return get_netbox_client().get(endpoint, params=filters)


@mcp.tool(
    annotations={"readOnlyHint": True},
    description="""
    Perform global search across NetBox infrastructure.

    Searches names, descriptions, IP addresses, serial numbers, asset tags,
    and other key fields across multiple object types.

    Args:
        query: Search term (device names, IPs, serial numbers, hostnames, site names)
               Examples: 'switch01', 'NYC-DC1', 'SN123456'
               An IP query is a starts-with match ('10.0.0.1' also matches 10.0.0.10).
               For an exact IP, use netbox_get_objects with the 'address' filter.
        object_types: Limit search to specific types (optional)
                     Default: ["""
    + "', '".join(DEFAULT_SEARCH_TYPES)
    + """]
                     Examples: ['dcim.device', 'ipam.ipaddress', 'dcim.site']
        fields: Optional list of specific fields to return (reduces response size) IT IS STRONGLY RECOMMENDED TO USE THIS PARAMETER TO MINIMIZE TOKEN USAGE.
                - None or [] = returns all fields (no filtering)
                - ['id', 'name'] = returns only specified fields
                Examples: ['id', 'name', 'status'], ['address', 'dns_name']
                Uses NetBox's native field filtering via ?fields= parameter
        limit: Max results per object type (default 5, max 100)

    Returns:
        Dictionary with object_type keys and list of matching objects.
        All searched types present in result (empty list if no matches).
        If some types cannot be searched, their list is empty too. If none can be
        searched (e.g. invalid token, NetBox unreachable), the call fails.

    Example:
        # Search for anything matching "switch"
        results = netbox_search_objects('switch')
        # Returns: {
        #   'dcim.device': [{'id': 1, 'name': 'switch-01', ...}],
        #   'dcim.site': [],
        #   ...
        # }

        # Limit search to specific types with field projection
        results = netbox_search_objects(
            'NYC',
            object_types=['dcim.site', 'dcim.location'],
            fields=['id', 'name', 'status']
        )
    """,
)
def netbox_search_objects(
    query: str,
    object_types: list[str] | None = None,
    fields: list[str] | None = None,
    limit: Annotated[int, Field(default=5, ge=1, le=100)] = 5,
) -> dict[str, list[dict]]:
    """
    Perform global search across NetBox infrastructure.
    """
    search_types = object_types if object_types is not None else DEFAULT_SEARCH_TYPES

    # Validate all object types exist in mapping
    for obj_type in search_types:
        if obj_type not in NETBOX_OBJECT_TYPES:
            valid_types = "\n".join(f"- {t}" for t in sorted(NETBOX_OBJECT_TYPES.keys()))
            raise ValueError(f"Invalid object_type '{obj_type}'. Must be one of:\n{valid_types}")

    results = {obj_type: [] for obj_type in search_types}
    errors: list[Exception] = []
    logger = logging.getLogger(__name__)
    client = get_netbox_client()

    # Build results dictionary (error-resilient)
    for obj_type in results:
        try:
            endpoint, fallback = _get_endpoint_info(obj_type)
            response = client.get(
                endpoint,
                params={
                    "q": query,
                    "limit": limit,
                    "fields": ",".join(fields) if fields else None,
                },
                fallback_endpoint=fallback,
            )
            # Extract results array from paginated response
            results[obj_type] = response.get("results", [])
        except Exception as e:
            # Continue searching other types if one fails
            # results[obj_type] already has empty list
            logger.warning(f"Search of {obj_type} failed: {e!r}")
            errors.append(e)

    # Empty lists would read as "no matches" when nothing was searched at all
    if errors and len(errors) == len(results):
        raise errors[0]

    return results


@mcp.tool(annotations={"readOnlyHint": True})
def netbox_get_available_prefixes(
    parent_id: int,
    prefix_length: Annotated[int | None, Field(ge=0, le=128)] = None,
    vrf_id: int | Literal["global"] | None = None,
    limit: Annotated[int, Field(default=5, ge=1, le=100)] = 5,
) -> list[dict]:
    """
    Find space inside a prefix that is not covered by a child prefix. Read-only.

    Only child prefixes are considered. IP addresses and IP ranges assigned directly
    under the parent are not subtracted, so check ipam.ipaddress and ipam.iprange
    (e.g. with the "parent" filter) before treating a candidate as empty.

    VRF handling: free space is computed only against child prefixes in the same VRF as
    the parent prefix. The same CIDR often exists globally and in VRFs, so look up the
    parent ID with its VRF and pass vrf_id to avoid answering for the wrong routing table:

        # Parent in VRF 5
        prefixes = netbox_get_objects("ipam.prefix", {"prefix": "10.0.0.0/16", "vrf_id": 5}, fields=["id"])
        netbox_get_available_prefixes(parent_id=prefixes["results"][0]["id"], vrf_id=5, prefix_length=26)

        # Parent in the global table: the filter takes "null", this tool takes "global"
        prefixes = netbox_get_objects("ipam.prefix", {"prefix": "10.0.0.0/16", "vrf_id": "null"}, fields=["id"])
        netbox_get_available_prefixes(parent_id=prefixes["results"][0]["id"], vrf_id="global", prefix_length=26)

    Returns a list of {"family", "prefix", "vrf"} items. An empty list means there is no
    free space of that size.

    Args:
        parent_id: ID of the parent prefix (ipam.prefix)
        prefix_length: Optional mask length (e.g. 26). When set, free blocks too small
                       are dropped and the rest are split into candidates of this size.
                       When omitted, free blocks are returned as NetBox reports them
                       (maximal blocks, e.g. 10.0.4.0/22).
        vrf_id: Optional VRF check. Pass a VRF ID, or "global" for the global table.
                The call fails if the parent prefix is in a different VRF.
        limit: Max number of items returned (default 5, max 100)
    """
    endpoint, fallback = _get_endpoint_info("ipam.prefix")
    client = get_netbox_client()

    if vrf_id is not None:
        parent = client.get(
            endpoint,
            id=parent_id,
            params={"fields": "id,prefix,vrf"},
            fallback_endpoint=fallback,
        )
        parent_vrf = parent.get("vrf")
        actual = parent_vrf.get("id") if parent_vrf else None
        expected = None if vrf_id == "global" else vrf_id
        if actual != expected:
            actual_desc = f"VRF {actual}" if actual is not None else "the global table"
            expected_desc = "the global table" if expected is None else f"VRF {expected}"
            raise ValueError(
                f"Prefix {parent_id} ({parent.get('prefix')}) belongs to {actual_desc}, "
                f"not {expected_desc}."
            )

    blocks = client.get(
        f"{endpoint}/{parent_id}/available-prefixes",
        fallback_endpoint=f"{fallback}/{parent_id}/available-prefixes" if fallback else None,
    )

    if prefix_length is None:
        return blocks[:limit]

    results: list[dict] = []
    for block in blocks:
        network = ipaddress.ip_network(block["prefix"], strict=False)
        if prefix_length < network.prefixlen or prefix_length > network.max_prefixlen:
            continue
        remaining = limit - len(results)
        for subnet in islice(network.subnets(new_prefix=prefix_length), remaining):
            results.append(
                {"family": block.get("family"), "prefix": str(subnet), "vrf": block.get("vrf")}
            )
        if len(results) >= limit:
            break
    return results


def write_policy() -> WritePolicy:
    """Return the policy that allows writes to the core NetBox apps except users, core and extras."""
    return WritePolicy(
        allowed_patterns=(
            "circuits.*",
            "dcim.*",
            "ipam.*",
            "tenancy.*",
            "virtualization.*",
            "vpn.*",
            "wireless.*",
        )
    )


@mcp.tool(
    tags={"write"},
    annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True},
)
async def netbox_update_object(
    object_type: str,
    object_id: int,
    delta: Annotated[dict[str, Any], Field(min_length=1)],
    ctx: Context,
    policy: WritePolicy = Depends(write_policy),  # noqa: B008 - FastMCP dependency
) -> dict | mcp_types.InputRequiredResult:
    """
    Update fields of an existing NetBox object. Writes only if the user approves.

    On clients without elicitation support, it returns an error without writing.

    Args:
        object_type: String representing the NetBox object type (e.g. "dcim.device", "ipam.ipaddress")
        object_id: The numeric ID of the object to update
        delta: A dict of the fields to change and their new values, sent as is as the body of
               PATCH /api/<endpoint>/<id>/ (e.g. {"status": "decommissioning"}).
               However, NetBox ignores fields that the endpoint does not define.

    Returns:
        The updated object dict
    """
    if object_type not in NETBOX_OBJECT_TYPES:
        valid_types = "\n".join(f"- {t}" for t in sorted(NETBOX_OBJECT_TYPES.keys()))
        raise ValueError(f"Invalid object_type. Must be one of:\n{valid_types}")

    try:
        policy.validate(object_type)
    except PolicyViolationError as error:
        raise ToolError(str(error)) from error

    request_context = ctx.request_context
    if request_context is None:
        raise ToolError("No MCP request to ask the user through")
    if not ctx.session.check_client_capability(
        mcp_types.ClientCapabilities(elicitation=mcp_types.ElicitationCapability())
    ):
        raise ToolError("The client does not support elicitation")

    endpoint, _ = _get_endpoint_info(object_type)
    client = get_netbox_client()
    logger = logging.getLogger(__name__)

    current_object = await asyncio.to_thread(client.get, endpoint, id=object_id)
    approved_object = None
    while current_object != approved_object:
        message = update_diff(object_type, current_object, delta)

        # On MCP 2026-07-28, the user has answered this request only if the request state holds
        # the object shown in it.
        if (
            request_context.protocol_version in MODERN_PROTOCOL_VERSIONS
            and ctx.request_state != json.dumps(current_object)
        ):
            return mcp_types.InputRequiredResult(
                request_state=json.dumps(current_object),
                input_requests={
                    "approval": mcp_types.ElicitRequest(
                        params=mcp_types.ElicitRequestFormParams(
                            message=message,
                            requested_schema=parse_elicit_response_type(bool).schema,
                        ),
                    )
                },
            )

        approval_response = await _elicit(ctx, request_context.protocol_version, message)
        match approval_response:
            case AcceptedElicitation(data=True):
                logger.info(f"The user approved the update of {object_type} {object_id}")
            case AcceptedElicitation(data=False):
                logger.info(f"The user answered no to the update of {object_type} {object_id}")
                raise ToolError("The user answered no to the update")
            case DeclinedElicitation():
                logger.info(f"The user declined the update of {object_type} {object_id}")
                raise ToolError("The user declined the update")
            case CancelledElicitation():
                logger.info(f"The user cancelled the update of {object_type} {object_id}")
                raise ToolError("The user cancelled the update")
            case _:
                raise ToolError("The client sent an unknown response")

        approved_object = current_object
        current_object = await asyncio.to_thread(client.get, endpoint, id=object_id)

    try:
        updated_object = await asyncio.to_thread(client.update, endpoint, object_id, delta)
    except httpx2.HTTPStatusError as e:
        # NetBox's response body says which field it rejected and why.
        raise ToolError(f"{e}\n{e.response.text}") from e
    # Log only the field names: the values can hold secrets, such as in custom fields.
    logger.info(f"Updated {object_type} {object_id}: {', '.join(delta)}")
    return updated_object


def update_diff(object_type: str, current_object: dict, delta: dict) -> str:
    """
    Make a diff of a NetBox object before and after an update, for the user to review.

    Args:
        object_type: The NetBox object type of the object (e.g. "dcim.device")
        current_object: The object as it is in NetBox
        delta: New values for the fields to update

    Returns:
        A header naming the object, followed by a unified diff of the object as JSON
    """

    def dumper(value: Any) -> str:
        return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False)

    requested_object = {**current_object, **delta}
    # custom_fields maps each custom field to its value, and delta["custom_fields"] holds only
    # the custom fields being changed. Replacing the whole dict would make the diff show the
    # other custom fields as removed, so merge the changes into the existing dict instead.
    if "custom_fields" in delta:
        requested_object["custom_fields"] = {
            **current_object.get("custom_fields", {}),
            **delta["custom_fields"],
        }
    diff = difflib.unified_diff(
        # JSON separates lines only with "\n". splitlines() would also split a value at a
        # character such as U+2028, which JSON allows in a string as it is.
        dumper(current_object).split("\n"),
        dumper(requested_object).split("\n"),
        fromfile="current",
        tofile="requested",
        lineterm="",
    )
    object_type_name = NETBOX_OBJECT_TYPES[object_type]["name"]
    header = f"Update {object_type_name} {dumper(current_object['display'])} (ID {current_object['id']}):"
    return "\n".join([header, *diff])


async def _elicit(
    ctx: Context, protocol_version: str, message: str
) -> AcceptedElicitation[bool] | DeclinedElicitation | CancelledElicitation:
    """
    Elicit the user's approval.

    On MCP 2026-07-28, the tool must first send the request in an InputRequiredResult.

    Args:
        ctx: The context of the tool call
        protocol_version: The MCP protocol version of the connection
        message: The message that asks the user for approval

    Returns:
        The user's response to the approval request, as ctx.elicit returns it

    Raises:
        ToolError: If the response is not valid, or the protocol version is not supported
    """
    if protocol_version in HANDSHAKE_PROTOCOL_VERSIONS:
        return await ctx.elicit(message, response_type=bool)
    if protocol_version not in MODERN_PROTOCOL_VERSIONS:
        raise ToolError("This MCP protocol version is not supported")

    match ctx.input_responses:
        case {"approval": mcp_types.ElicitResult(action="accept", content=content)}:
            # Raises unless the content follows the requested schema:
            # {"type": "object", "properties": {"value": {"type": "boolean"}}, "required": ["value"]}
            # As in ctx.elicit, a value that reads as yes or no (such as "yes", "no", 1 or 0)
            # also counts as a boolean.
            return handle_elicit_accept(parse_elicit_response_type(bool), content)
        case {"approval": mcp_types.ElicitResult(action="decline")}:
            return DeclinedElicitation()
        case {"approval": mcp_types.ElicitResult(action="cancel")}:
            return CancelledElicitation()
        case _:
            raise ToolError("The client sent no valid response to the approval request")


def _get_endpoint_info(object_type: str) -> tuple[str, str | None]:
    """
    Returns (endpoint, fallback_endpoint) for the given object type.

    The fallback_endpoint is used for NetBox version compatibility when
    an endpoint path has changed between versions.

    Args:
        object_type: The NetBox object type (e.g., "dcim.device")

    Returns:
        Tuple of (endpoint, fallback_endpoint). fallback_endpoint is None
        if no fallback is needed for this object type.
    """
    type_info = NETBOX_OBJECT_TYPES[object_type]
    return type_info["endpoint"], type_info.get("fallback_endpoint")


def discover_plugin_types(client: NetBoxRestClient) -> dict[str, dict[str, str]]:
    """Discover plugin object types from NetBox's object-types API.

    Queries the NetBox instance for installed plugin models that have REST API
    endpoints and returns them in the same format as NETBOX_OBJECT_TYPES.

    Args:
        client: Initialized NetBox REST API client

    Returns:
        Dict mapping type keys (e.g. "netbox_dns.zone") to endpoint info dicts.
        Returns empty dict on any error (graceful degradation).
    """
    logger = logging.getLogger(__name__)
    plugin_types: dict[str, dict[str, str]] = {}

    try:
        # Paginate through all object types
        offset = 0
        limit = 100
        api_path = urlsplit(client.api_url).path.strip("/")
        while True:
            response = client.get(
                "core/object-types",
                params={"limit": limit, "offset": offset},
                fallback_endpoint="extras/object-types",  # NetBox < 4.4
            )

            results = response.get("results", [])
            for obj_type in results:
                # Only include plugin models with REST API endpoints
                if not obj_type.get("is_plugin_model", False):
                    continue

                rest_url = obj_type.get("rest_api_endpoint")
                if not rest_url:
                    continue

                app_label = obj_type.get("app_label", "")
                model = obj_type.get("model", "")
                if not app_label or not model:
                    continue

                type_key = f"{app_label}.{model}"

                # Skip if it would collide with a core type
                if type_key in NETBOX_OBJECT_TYPES:
                    logger.debug(f"Skipping plugin type '{type_key}': collides with core type")
                    continue

                # Convert REST URL to endpoint path:
                # "/api/plugins/netbox-dns/zones/" -> "plugins/netbox-dns/zones"
                endpoint = rest_url.strip("/")
                if api_path and endpoint.startswith(f"{api_path}/"):
                    endpoint = endpoint[len(api_path) + 1 :]
                if endpoint.startswith("api/"):
                    endpoint = endpoint[4:]

                # Build a display name from the model name
                display_name = obj_type.get("display", model)

                plugin_types[type_key] = {
                    "name": display_name,
                    "endpoint": endpoint,
                }

            # Check if there are more pages
            if not results or not response.get("next"):
                break
            offset += len(results)

    except (httpx2.HTTPError, ValueError, KeyError) as e:
        logger.warning(f"Plugin discovery failed, continuing with core types only: {e}")
        return {}

    if plugin_types:
        logger.info(
            f"Discovered {len(plugin_types)} plugin object types: "
            + ", ".join(sorted(plugin_types.keys()))
        )
    else:
        logger.info("No plugin object types discovered")

    return plugin_types


async def _update_tool_descriptions() -> None:
    """Update tool descriptions to reflect the current NETBOX_OBJECT_TYPES registry.

    The type list in netbox_get_objects's description is built at import time.
    After plugin discovery adds new types, this refreshes the description so
    LLMs see the full list of available types.
    """
    type_list = "\n".join(f"- {t}" for t in sorted(NETBOX_OBJECT_TYPES.keys()))
    tool = await mcp.get_tool("netbox_get_objects")
    if tool and tool.description:
        # Replace the type list portion of the description
        desc = tool.description
        marker = "Valid object_type values:"
        idx = desc.find(marker)
        if idx != -1:
            # Keep everything up to and including the marker, then append new list
            prefix = desc[: idx + len(marker)]
            suffix_marker = "See NetBox API documentation"
            suffix_idx = desc.find(suffix_marker)
            suffix = (
                f"\n\n    {suffix_marker}" + desc[suffix_idx + len(suffix_marker) :]
                if suffix_idx != -1
                else ""
            )
            tool.description = f"{prefix}\n\n{type_list}{suffix}"


def main() -> None:
    """Main entry point for the MCP server."""
    global netbox, token_passthrough

    cli_overlay: dict[str, Any] = parse_cli_args()

    try:
        settings = Settings(**cli_overlay)
    except Exception as e:
        print(f"Configuration error: {e}", file=sys.stderr)  # noqa: T201 - before logging configured
        sys.exit(1)

    configure_logging(settings.log_level)
    logger = logging.getLogger(__name__)

    logger.info("Starting NetBox MCP Server")
    logger.info(f"Effective configuration: {settings.get_effective_config_summary()}")

    if not settings.verify_ssl:
        logger.warning(
            "SSL certificate verification is DISABLED. "
            "This is insecure and should only be used for testing."
        )

    if settings.transport == "http" and settings.host in ["0.0.0.0", "::", "[::]"]:  # noqa: S104 - checking, not binding
        logger.warning(
            f"HTTP transport is bound to {settings.host}:{settings.port}, which exposes the "
            "service to all network interfaces (IPv4/IPv6). This is insecure and should only be "
            "used for testing. Ensure this is secured with TLS/reverse proxy if exposed to network."
        )
    elif settings.transport == "http" and settings.host not in [
        "127.0.0.1",
        "localhost",
    ]:
        logger.info(
            f"HTTP transport is bound to {settings.host}:{settings.port}. "
            "Ensure this is secured with TLS/reverse proxy if exposed to network."
        )

    try:
        netbox = NetBoxRestClient(
            url=str(settings.netbox_url),
            token=settings.netbox_token.get_secret_value() if settings.netbox_token else None,
            verify_ssl=settings.verify_ssl,
            extra_headers={
                name: value.get_secret_value()
                for name, value in settings.netbox_extra_headers.items()
            },
        )
        logger.debug("NetBox client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize NetBox client: {e}")
        sys.exit(1)

    if settings.enable_plugin_discovery:
        plugin_types = discover_plugin_types(netbox)
        if plugin_types:
            NETBOX_OBJECT_TYPES.update(plugin_types)
            asyncio.run(_update_tool_descriptions())

    if settings.enable_write_tools:
        logger.warning(
            "Write tools are enabled. netbox_update_object can change NetBox data "
            "after the user approves each change."
        )
        mcp.enable(tags={"write"})

    try:
        if settings.transport == "stdio":
            logger.info("Starting stdio transport")
            mcp.run(transport="stdio")
        elif settings.transport == "http":
            logger.info(f"Starting HTTP transport on {settings.host}:{settings.port}")
            if settings.token_passthrough:
                token_passthrough = True
                mcp.auth = NetBoxTokenVerifier(netbox)
                logger.info("Token passthrough enabled: each client must send its own NetBox token")
                for warning in passthrough_warnings(settings):
                    logger.warning(warning)
            elif (auth := build_http_auth(settings.mcp_auth_token)) is not None:
                # FastMCP reads mcp.auth when it builds the HTTP app at run time,
                # so this assignment wires it (the 401 tests verify enforcement).
                mcp.auth = auth
                logger.info("HTTP transport authentication enabled (bearer token required)")
            else:
                logger.warning(
                    "HTTP transport is running without authentication. Set "
                    "MCP_AUTH_TOKEN, or place the server behind an authenticating "
                    "TLS reverse proxy or gateway before exposing it to a network."
                )
            middleware = [
                Middleware(
                    CORSMiddleware,
                    allow_origins=settings.cors_origins,
                    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
                    allow_headers=[
                        "Authorization",
                        # Sent with every request from MCP revision 2026-07-28 on
                        "mcp-method",
                        "mcp-name",
                        "mcp-protocol-version",
                        "mcp-session-id",
                    ],
                    expose_headers=["mcp-session-id"],
                )
            ]
            mcp.run(transport="http", host=settings.host, port=settings.port, middleware=middleware)
    except Exception as e:
        logger.error(f"Failed to start MCP server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
