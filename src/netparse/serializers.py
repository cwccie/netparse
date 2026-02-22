"""Serialization helpers for converting parsed configs to JSON and YAML."""

from __future__ import annotations

import json
import logging
from typing import Any

import yaml

logger = logging.getLogger(__name__)


def to_json(
    data: dict[str, Any],
    indent: int = 2,
    sort_keys: bool = False,
) -> str:
    """Serialize a parsed configuration dict to JSON string.

    Args:
        data: Parsed configuration dict (from ConfigParser).
        indent: JSON indentation level. Set to None for compact output.
        sort_keys: Whether to sort dictionary keys alphabetically.

    Returns:
        JSON string representation.
    """
    return json.dumps(data, indent=indent, sort_keys=sort_keys, ensure_ascii=False)


def to_yaml(
    data: dict[str, Any],
    default_flow_style: bool = False,
) -> str:
    """Serialize a parsed configuration dict to YAML string.

    Args:
        data: Parsed configuration dict (from ConfigParser).
        default_flow_style: If True, use inline/flow style for small structures.

    Returns:
        YAML string representation.
    """
    return yaml.dump(
        data,
        default_flow_style=default_flow_style,
        sort_keys=False,
        allow_unicode=True,
        width=120,
    )


def from_json(text: str) -> dict[str, Any]:
    """Deserialize a JSON string back into a config dict.

    Args:
        text: JSON string.

    Returns:
        Parsed dict.
    """
    result = json.loads(text)
    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object at top level")
    return result


def from_yaml(text: str) -> dict[str, Any]:
    """Deserialize a YAML string back into a config dict.

    Args:
        text: YAML string.

    Returns:
        Parsed dict.
    """
    result = yaml.safe_load(text)
    if not isinstance(result, dict):
        raise ValueError("Expected a YAML mapping at top level")
    return result
