"""Shared fixtures for the test suite."""

from collections.abc import Iterator

import pytest

from netbox_mcp_server.server import mcp


@pytest.fixture
def write_tools_enabled() -> Iterator[None]:
    """Enable the write tools for one test, then hide them again as by default."""
    mcp.enable(tags={"write"})
    yield
    mcp.disable(tags={"write"})
