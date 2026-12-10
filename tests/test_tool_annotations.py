"""Tests for MCP tool annotations."""

import asyncio

from netbox_mcp_server.server import mcp


def test_default_tools_declare_read_only_hint():
    """Each tool registered by default must declare readOnlyHint, because it only reads."""
    tools = asyncio.run(mcp.list_tools())

    assert tools
    for tool in tools:
        assert tool.annotations is not None, tool.name
        assert tool.annotations.read_only_hint is True, tool.name
