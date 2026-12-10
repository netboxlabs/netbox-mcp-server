"""Tests for MCP tool annotations."""

import asyncio
from collections.abc import Iterator

import pytest

from netbox_mcp_server.server import mcp


def test_default_tools_declare_read_only_hint():
    """Each tool registered by default must declare readOnlyHint, because it only reads."""
    tools = asyncio.run(mcp.list_tools())

    assert tools
    for tool in tools:
        assert tool.annotations is not None, tool.name
        assert tool.annotations.read_only_hint is True, tool.name


@pytest.fixture
def write_tools_enabled() -> Iterator[None]:
    """Enable the write tools for one test, then hide them again as by default."""
    mcp.enable(tags={"write"})
    yield
    mcp.disable(tags={"write"})


@pytest.mark.usefixtures("write_tools_enabled")
def test_write_tools_are_listed_in_addition_to_read_only_tools():
    """With write tools enabled, both read-only and write tools are listed."""
    tools = asyncio.run(mcp.list_tools())
    read_only_tools = [tool for tool in tools if "write" not in tool.tags]
    write_tools = [tool for tool in tools if "write" in tool.tags]

    assert len(read_only_tools) > 0
    assert len(write_tools) > 0
    for tool in write_tools:
        assert tool.annotations is not None, tool.name
        assert tool.annotations.read_only_hint is False, tool.name
