"""Tests for the netbox_update_object tool."""

from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import Mock

import pytest
from fastmcp import Client
from fastmcp.client.elicitation import ElicitResult

from netbox_mcp_server import server

pytestmark = pytest.mark.usefixtures("write_tools_enabled")


class NetBoxFake:
    """A NetBox that keeps objects in memory and applies updates to them."""

    def __init__(self) -> None:
        self.objects: dict[tuple[str, int], dict] = {}

    def get(self, endpoint: str, id: int) -> dict:
        return self.objects[endpoint, id]

    def update(self, endpoint: str, id: int, data: dict) -> dict:
        self.objects[endpoint, id] = {**self.objects[endpoint, id], **data}
        return self.objects[endpoint, id]


class UserSpy:
    """A user who gives `answer` to every message from a tool, and keeps the messages."""

    def __init__(self) -> None:
        self.answer: Any = None
        self.received_messages: list[str] = []

    async def __call__(self, message: str, response_type: Any, params: Any, context: Any) -> Any:
        self.received_messages.append(message)
        return self.answer


@pytest.fixture
def netbox(monkeypatch: pytest.MonkeyPatch) -> NetBoxFake:
    """Replace the NetBox client with a NetBoxFake."""
    netbox_fake = NetBoxFake()
    # Replacing `netbox` in server.py makes the MCP tools call NetBoxFake instead of NetBox.
    monkeypatch.setattr(server, "netbox", netbox_fake)
    return netbox_fake


@pytest.fixture
def user() -> UserSpy:
    """Create the user who answers the approval requests."""
    return UserSpy()


@pytest.fixture(params=["legacy", "2026-07-28"])
async def mcp_client(request: pytest.FixtureRequest, user: UserSpy) -> AsyncIterator[Client]:
    """Connect an MCP client for each mode, used by `user`."""
    async with Client(server.mcp, mode=request.param, elicitation_handler=user) as client:
        yield client


def test_update_diff_is_a_diff_of_the_object_before_and_after_the_update():
    """The diff has a header naming the object, followed by the object before and after."""
    device = {"id": 12, "display": "sw-01", "description": "Core"}

    assert server.update_diff("dcim.device", device, {"description": "Spare"}) == "\n".join(
        [
            'Update Device "sw-01" (ID 12):',
            "--- current",
            "+++ requested",
            "@@ -1,5 +1,5 @@",
            " {",
            '-  "description": "Core",',
            '+  "description": "Spare",',
            '   "display": "sw-01",',
            '   "id": 12',
            " }",
        ]
    )


def test_update_diff_keeps_each_value_on_one_line():
    """A line break in a value or in the display name does not add a line to the diff."""
    device = {"id": 12, "display": "sw-01\n--- current", "description": "Core"}

    diff = server.update_diff("dcim.device", device, {"description": "Spare\u2028+ fake line"})

    assert diff == "\n".join(
        [
            'Update Device "sw-01\\n--- current" (ID 12):',
            "--- current",
            "+++ requested",
            "@@ -1,5 +1,5 @@",
            " {",
            '-  "description": "Core",',
            '+  "description": "Spare\u2028+ fake line",',
            '   "display": "sw-01\\n--- current",',
            '   "id": 12',
            " }",
        ]
    )


async def test_writes_when_the_user_approves(
    mcp_client: Client, user: UserSpy, netbox: NetBoxFake, monkeypatch: pytest.MonkeyPatch
):
    """When the user approves, the tool updates the object and returns it."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device
    update_diff = Mock(return_value="The diff of the update")
    monkeypatch.setattr(server, "update_diff", update_diff)

    # The user will approve the change.
    user.answer = True

    delta = {"description": "Spare"}
    tool_result = await mcp_client.call_tool(
        "netbox_update_object",
        {"object_type": "dcim.device", "object_id": old_device["id"], "delta": delta},
    )

    # After the write, check that the user was asked for approval and NetBox has the change.
    update_diff.assert_called_with("dcim.device", old_device, delta)
    assert user.received_messages == [update_diff.return_value]
    expected_device = {**old_device, **delta}
    assert netbox.objects["dcim/devices", old_device["id"]] == expected_device
    assert tool_result.data == expected_device


# MCP defines three actions for the user's answer:
# - `"accept"`: the user submitted a reply
# - `"decline"`: the user explicitly declined the request
# - `"cancel"`: the user dismissed the request without making a choice
# A FastMCP elicitation handler returns the user's reply (here `True` or `False`) for
# `"accept"`, and `ElicitResult(action="decline")` or `ElicitResult(action="cancel")` for the
# other two. This test checks each way the user can refuse.
# https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation (Response Actions)
# https://gofastmcp.com/clients/elicitation (Response Actions)
@pytest.mark.parametrize(
    "answer",
    [
        # The user answers no.
        False,
        # The user declines.
        ElicitResult(action="decline"),
        # The user dismisses the request without choosing.
        ElicitResult(action="cancel"),
    ],
    ids=["no", "decline", "cancel"],
)
async def test_does_not_write_when_the_user_does_not_approve(
    mcp_client: Client, user: UserSpy, netbox: NetBoxFake, answer: bool | ElicitResult
):
    """When the user does not approve, the tool does not change the object."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    # The user will not approve the change.
    user.answer = answer

    delta = {"description": "Spare"}
    tool_result = await mcp_client.call_tool(
        "netbox_update_object",
        {"object_type": "dcim.device", "object_id": old_device["id"], "delta": delta},
        raise_on_error=False,
    )

    assert tool_result.is_error is True
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device
