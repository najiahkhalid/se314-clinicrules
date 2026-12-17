"""Helper shared by the ADTs' ``_check_rep()`` methods."""
from __future__ import annotations


def require_rep(condition: bool, message: str) -> bool:
    """Assert one clause of a representation invariant.

    An explicit ``raise`` is used instead of a bare ``assert`` so that calling ``_check_rep()`` directly
    still detects violations when Python runs with ``-O`` (which strips ``assert`` statements).

    Requires: nothing.
    Ensures: returns ``True`` iff ``condition`` is true; otherwise raises and returns nothing.
    Args:
        condition: the invariant clause that must hold.
        message: which clause it is (shown in the failure).
    Returns:
        ``True`` (so callers may write ``assert self._check_rep()``).
    Raises:
        AssertionError: if ``condition`` is false.
    """
    if not condition:
        raise AssertionError(f"representation invariant violated: {message}")
    return True
