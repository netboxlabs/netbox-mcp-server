"""Tests for the netbox_update_object tool."""

from collections.abc import AsyncIterator
from enum import Enum
from http import HTTPStatus
from typing import Any
from unittest.mock import Mock

import httpx2
import mcp_types
import pytest
from fastmcp import Client
from fastmcp.client.elicitation import ElicitResult
from fastmcp.exceptions import ToolError
from mcp.shared.exceptions import MCPError

from netbox_mcp_server import server

pytestmark = pytest.mark.usefixtures("write_tools_enabled")


class NetBoxPermission(Enum):
    """The actions a NetBox permission allows on objects, as far as these tests need."""

    VIEW = "view"
    CHANGE = "change"


class NetBoxFake:
    """A NetBox that keeps objects in memory and checks permissions the way NetBox does."""

    def __init__(
        self,
        permissions: frozenset[NetBoxPermission] = frozenset(
            {NetBoxPermission.VIEW, NetBoxPermission.CHANGE}
        ),
    ) -> None:
        self.objects: dict[tuple[str, int], dict] = {}
        self.permissions = permissions

    def get(self, endpoint: str, id: int) -> dict:
        if NetBoxPermission.VIEW not in self.permissions:
            status = HTTPStatus.FORBIDDEN
        elif (endpoint, id) not in self.objects:
            status = HTTPStatus.NOT_FOUND
        else:
            status = HTTPStatus.OK
        request = httpx2.Request("GET", f"https://netbox.example.com/api/{endpoint}/{id}/")
        response = httpx2.Response(status, json=self.objects.get((endpoint, id)), request=request)
        response.raise_for_status()
        return response.json()

    def update(self, endpoint: str, id: int, data: dict) -> dict:
        if NetBoxPermission.CHANGE not in self.permissions:
            status = HTTPStatus.FORBIDDEN
            body = {"detail": "You do not have permission to perform this action."}
        elif (endpoint, id) not in self.objects:
            status = HTTPStatus.NOT_FOUND
            body = None
        else:
            self.objects[endpoint, id] = {**self.objects[endpoint, id], **data}
            status = HTTPStatus.OK
            body = self.objects[endpoint, id]
        request = httpx2.Request("PATCH", f"https://netbox.example.com/api/{endpoint}/{id}/")
        response = httpx2.Response(status, json=body, request=request)
        response.raise_for_status()
        return response.json()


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


def test_update_diff_keeps_the_custom_fields_not_in_the_delta():
    """As NetBox merges custom fields on update, the other custom fields stay unchanged."""
    device = {"id": 12, "display": "sw-01", "custom_fields": {"owner": "neteng", "rack_unit": 4}}

    diff = server.update_diff("dcim.device", device, {"custom_fields": {"owner": "ops"}})

    assert diff == "\n".join(
        [
            'Update Device "sw-01" (ID 12):',
            "--- current",
            "+++ requested",
            "@@ -1,6 +1,6 @@",
            " {",
            '   "custom_fields": {',
            '-    "owner": "neteng",',
            '+    "owner": "ops",',
            '     "rack_unit": 4',
            "   },",
            '   "display": "sw-01",',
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


async def test_returns_an_error_when_netbox_denies_the_change(
    mcp_client: Client, user: UserSpy, netbox: NetBoxFake
):
    """When NetBox denies permission to change the object, the tool returns NetBox's reason."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device
    # The NetBox token may view objects but not change them.
    netbox.permissions = frozenset({NetBoxPermission.VIEW})

    # The user will approve the change.
    user.answer = True

    delta = {"description": "Spare"}
    with pytest.raises(ToolError, match="You do not have permission to perform this action"):
        await mcp_client.call_tool(
            "netbox_update_object",
            {"object_type": "dcim.device", "object_id": old_device["id"], "delta": delta},
        )

    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


@pytest.mark.parametrize(
    ("object_type", "type_info"),
    [
        ("users.token", {"name": "Token", "endpoint": "users/tokens"}),
        ("core.job", {"name": "Job", "endpoint": "core/jobs"}),
        ("extras.tag", {"name": "Tag", "endpoint": "extras/tags"}),
        ("netbox_dns.zone", {"name": "Zone", "endpoint": "plugins/netbox-dns/zones"}),
    ],
)
async def test_refuses_updates_to_restricted_object_types_before_contacting_netbox(
    object_type: str,
    type_info: dict[str, str],
    mcp_client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Updates to the users, core and extras apps and to plugins fail before using NetBox."""
    monkeypatch.setitem(server.NETBOX_OBJECT_TYPES, object_type, type_info)
    get_client = Mock()
    monkeypatch.setattr(server, "get_netbox_client", get_client)

    with pytest.raises(ToolError, match=f"Updates to {object_type} are not allowed"):
        await mcp_client.call_tool(
            "netbox_update_object",
            {"object_type": object_type, "object_id": 1, "delta": {"description": "Spare"}},
        )

    get_client.assert_not_called()


async def test_rejects_an_invalid_object_type(mcp_client: Client, netbox: NetBoxFake):
    """When the object type is not a NetBox object type, the tool returns an error."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    tool_result = await mcp_client.call_tool(
        "netbox_update_object",
        {
            # NetBox has no such object type.
            "object_type": "dcim.unknown",
            "object_id": old_device["id"],
            "delta": {"description": "Spare"},
        },
        raise_on_error=False,
    )

    assert tool_result.is_error is True
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


async def test_rejects_an_object_id_that_does_not_exist(mcp_client: Client, netbox: NetBoxFake):
    """When no object has the given ID, the tool returns an error."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    tool_result = await mcp_client.call_tool(
        "netbox_update_object",
        {
            "object_type": "dcim.device",
            # NetBox has no device with this ID.
            "object_id": 99,
            "delta": {"description": "Spare"},
        },
        raise_on_error=False,
    )

    assert tool_result.is_error is True
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


@pytest.mark.parametrize("mcp_client", ["2026-07-28"], indirect=True)
async def test_does_not_write_when_the_arguments_sent_with_the_answer_differ_from_the_asked_ones(
    mcp_client: Client, netbox: NetBoxFake
):
    """On MCP 2026-07-28, an approval only counts for the arguments the user was asked about."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    approved_arguments = {
        "object_type": "dcim.device",
        "object_id": old_device["id"],
        "delta": {"description": "Spare"},
    }
    input_required = await mcp_client.session.call_tool(
        "netbox_update_object", approved_arguments, allow_input_required=True
    )
    assert isinstance(input_required, mcp_types.InputRequiredResult)

    changed_arguments = {
        "object_type": "dcim.device",
        "object_id": old_device["id"],
        # The user approved "Spare", not "Retired".
        "delta": {"description": "Retired"},
    }
    with pytest.raises(MCPError) as rejection:
        await mcp_client.session.call_tool(
            "netbox_update_object",
            changed_arguments,
            input_responses={
                "approval": mcp_types.ElicitResult(action="accept", content={"value": True})
            },
            request_state=input_required.request_state,
            allow_input_required=True,
        )

    assert rejection.value.code == mcp_types.INVALID_PARAMS
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


@pytest.mark.parametrize("mcp_client", ["2026-07-28"], indirect=True)
async def test_does_not_write_when_the_answer_comes_without_the_request_state(
    mcp_client: Client, netbox: NetBoxFake
):
    """On MCP 2026-07-28, an approval without the request state the tool sent does not count."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    arguments = {
        "object_type": "dcim.device",
        "object_id": old_device["id"],
        "delta": {"description": "Spare"},
    }
    input_required = await mcp_client.session.call_tool(
        "netbox_update_object", arguments, allow_input_required=True
    )
    assert isinstance(input_required, mcp_types.InputRequiredResult)

    tool_result = await mcp_client.session.call_tool(
        "netbox_update_object",
        arguments,
        input_responses={
            "approval": mcp_types.ElicitResult(action="accept", content={"value": True})
        },
        # `input_required.request_state` is the evidence that these arguments are the ones the
        # user approved. Without that evidence, the tool asks again instead of writing.
        request_state=None,
        allow_input_required=True,
    )

    assert isinstance(tool_result, mcp_types.InputRequiredResult)
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


@pytest.mark.parametrize(
    "answer",
    [
        mcp_types.ElicitResult(action="accept"),
        mcp_types.ElicitResult(action="accept", content={}),
        mcp_types.ElicitResult(action="accept", content={"value": "maybe"}),
        mcp_types.ElicitResult(action="accept", content={"value": 2}),
    ],
    ids=["no content", "no value", "a string that is not yes or no", "a number other than 0 or 1"],
)
@pytest.mark.parametrize("mcp_client", ["2026-07-28"], indirect=True)
async def test_does_not_write_when_an_accepted_answer_has_an_invalid_value(
    mcp_client: Client, netbox: NetBoxFake, answer: mcp_types.ElicitResult
):
    """On MCP 2026-07-28, the tool does not write when an accepted answer has an invalid value."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    arguments = {
        "object_type": "dcim.device",
        "object_id": old_device["id"],
        "delta": {"description": "Spare"},
    }
    input_required = await mcp_client.session.call_tool(
        "netbox_update_object", arguments, allow_input_required=True
    )
    assert isinstance(input_required, mcp_types.InputRequiredResult)

    tool_result = await mcp_client.session.call_tool(
        "netbox_update_object",
        arguments,
        input_responses={"approval": answer},
        request_state=input_required.request_state,
    )

    assert tool_result.is_error is True
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


@pytest.mark.parametrize("mode", ["legacy", "2026-07-28"])
async def test_does_not_write_when_the_client_does_not_support_elicitation(
    netbox: NetBoxFake, mode: str
):
    """When the client does not declare elicitation, the tool does not write."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    # A client without an elicitation handler does not declare the elicitation capability.
    async with Client(server.mcp, mode=mode, elicitation_handler=None) as client:
        tool_result = await client.call_tool(
            "netbox_update_object",
            {
                "object_type": "dcim.device",
                "object_id": old_device["id"],
                "delta": {"description": "Spare"},
            },
            raise_on_error=False,
        )

    assert tool_result.is_error is True
    assert netbox.objects["dcim/devices", old_device["id"]] == old_device


@pytest.mark.parametrize(
    ("second_answer", "expected_description"),
    [(True, "Spare"), (False, "Core")],
    ids=["approve", "answer no"],
)
async def test_asks_again_when_the_object_changes_while_the_user_is_asked(
    netbox: NetBoxFake, second_answer: bool, expected_description: str
):
    """When the object changes while the user is asked, the write needs a new approval."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core", "status": "active"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device
    # The tool asks again even if the changed field is not one it updates.
    changed_device = {**old_device, "status": "offline"}

    async def approve_while_someone_changes_the_device(
        message: str, response_type: Any, params: Any, context: Any
    ) -> bool:
        if netbox.objects["dcim/devices", 12] == changed_device:
            return second_answer
        # Someone else changes the status while the user approves the first request.
        netbox.objects["dcim/devices", 12] = changed_device
        return True

    async with Client(
        server.mcp, mode="legacy", elicitation_handler=approve_while_someone_changes_the_device
    ) as client:
        await client.call_tool(
            "netbox_update_object",
            {
                "object_type": "dcim.device",
                "object_id": old_device["id"],
                "delta": {"description": "Spare"},
            },
            raise_on_error=False,
        )

    expected_device = {**changed_device, "description": expected_description}
    assert netbox.objects["dcim/devices", old_device["id"]] == expected_device


@pytest.mark.parametrize("mcp_client", ["2026-07-28"], indirect=True)
async def test_asks_again_when_the_object_changes_before_the_answer_comes(
    mcp_client: Client, netbox: NetBoxFake
):
    """On MCP 2026-07-28, the tool asks again if the object has changed before the answer."""
    old_device = {"id": 12, "display": "sw-01", "description": "Core", "status": "active"}
    netbox.objects["dcim/devices", old_device["id"]] = old_device

    delta = {"description": "Spare"}
    arguments = {"object_type": "dcim.device", "object_id": old_device["id"], "delta": delta}
    input_required = await mcp_client.session.call_tool(
        "netbox_update_object", arguments, allow_input_required=True
    )
    assert isinstance(input_required, mcp_types.InputRequiredResult)

    # Someone else changes the status while the user reads the prompt. The tool asks again even
    # if the changed field is not one it updates.
    changed_device = {**old_device, "status": "offline"}
    netbox.objects["dcim/devices", old_device["id"]] = changed_device

    second_result = await mcp_client.session.call_tool(
        "netbox_update_object",
        arguments,
        input_responses={
            "approval": mcp_types.ElicitResult(action="accept", content={"value": True})
        },
        request_state=input_required.request_state,
        allow_input_required=True,
    )
    assert isinstance(second_result, mcp_types.InputRequiredResult)
    assert netbox.objects["dcim/devices", old_device["id"]] == changed_device

    # The user approves the changed device.
    await mcp_client.session.call_tool(
        "netbox_update_object",
        arguments,
        input_responses={
            "approval": mcp_types.ElicitResult(action="accept", content={"value": True})
        },
        request_state=second_result.request_state,
    )
    assert netbox.objects["dcim/devices", old_device["id"]] == {**changed_device, **delta}
