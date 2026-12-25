#!/usr/bin/env python3
"""Adapter exposing OpenStrategist's branch policy to Bootstrap consumers."""
from __future__ import annotations

from policy import validate_branch


def is_valid_branch_name(name: str) -> bool:
    """Return whether the repository's canonical branch policy accepts name."""
    return not validate_branch(name)
