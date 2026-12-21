"""Tests for the write policy."""

import pytest

from netbox_mcp_server.policy import PolicyViolationError, WritePolicy


def test_allows_an_object_type_matching_an_allowed_pattern() -> None:
    """An object type matching an allowed pattern passes."""
    WritePolicy(allowed_patterns=("dcim.*",)).validate("dcim.device")


def test_refuses_an_object_type_matching_no_allowed_pattern() -> None:
    """An object type matching no allowed pattern is refused by the policy."""
    policy = WritePolicy(allowed_patterns=("dcim.*", "extras.tag"))

    with pytest.raises(PolicyViolationError) as error:
        policy.validate("extras.webhook")
    assert error.value.object_type == "extras.webhook"
