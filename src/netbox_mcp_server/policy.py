"""Policy deciding which NetBox object types the write tools may change."""

from dataclasses import dataclass
from fnmatch import fnmatchcase


@dataclass(frozen=True)
class WritePolicy:
    """A policy that lets the write tools change only the object types it allows.

    Attributes:
        allowed_patterns: Case-sensitive shell-style wildcard patterns of the allowed object
            type names, such as ``dcim.*``.
    """

    allowed_patterns: tuple[str, ...]

    def validate(self, object_type: str) -> None:
        """Check that the write tools may change objects of a type.

        Args:
            object_type: NetBox object type name, such as ``dcim.device``.

        Raises:
            PolicyViolationError: If the object type matches no allowed pattern.
        """
        for pattern in self.allowed_patterns:
            if fnmatchcase(object_type, pattern):
                return

        raise PolicyViolationError(object_type)


class PolicyViolationError(Exception):
    """A write policy refuses changes to an object type.

    Attributes:
        object_type: The refused NetBox object type name.
    """

    def __init__(self, object_type: str) -> None:
        """Create an error for an object type that a write policy refuses.

        Args:
            object_type: The refused NetBox object type name.
        """
        super().__init__(f"Updates to {object_type} are not allowed by the write policy")
        self.object_type = object_type
