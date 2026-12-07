"""Tests for MCP tool descriptions."""

import asyncio

from netbox_mcp_server.server import mcp


def test_get_objects_description_warns_about_field_specific_lookup_support():
    """The LLM-facing filter guidance should not imply universal lookup support."""
    tool = asyncio.run(mcp.get_tool("netbox_get_objects"))

    assert tool is not None
    assert tool.description is not None
    description = tool.description

    assert "Lookup support is field-specific" in description
    assert "silently ignore unsupported" in description
    assert "'__in' suffix is not supported" in description
    assert "{'name__ic': 'switch', 'id__in'" not in description
    assert "id__in': [1, 2, 3]" not in description


def _description(name: str) -> str:
    """Return a tool's description as MCP clients receive it."""
    tool = asyncio.run(mcp.get_tool(name))
    assert tool is not None
    assert tool.description is not None
    return tool.description


def test_changelog_description_keeps_filter_guidance():
    """FastMCP drops docstring text after Args, so the filter guidance must come first."""
    description = _description("netbox_get_changelogs")

    assert "Filtering options include:" in description
    assert "Common changelog response fields include:" in description
    # NetBox only accepts these values; "created"/"updated"/"deleted" return HTTP 400
    assert "action: Filter by action type (create, update, delete)" in description
    assert "created, updated, deleted" not in description
    # Neither field is in the ObjectChange REST serializer (NetBox 4.2 through 4.7)
    assert "object_data:" not in description
    assert "object_data_v2:" not in description


def test_available_prefixes_description_keeps_vrf_guidance():
    """The VRF lookup examples must reach clients, not only the docstring."""
    description = _description("netbox_get_available_prefixes")

    assert "VRF handling:" in description
    assert 'this tool takes "global"' in description
