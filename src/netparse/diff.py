"""Configuration diff engine.

Compares two parsed configuration dicts and produces a structured diff
showing what was added, removed, and modified between them.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ConfigDiff:
    """Computes structured diffs between two parsed configurations.

    Usage::

        differ = ConfigDiff()
        result = differ.diff(old_config, new_config)
        # result = {
        #     "added": {...},      # keys/sections present in new but not old
        #     "removed": {...},    # keys/sections present in old but not new
        #     "modified": {...},   # keys/sections present in both but changed
        #     "unchanged_keys": [...],  # keys that are identical
        # }
    """

    def __init__(self, ignore_keys: set[str] | None = None) -> None:
        """Initialize the differ.

        Args:
            ignore_keys: Set of top-level keys to ignore in comparison
                        (e.g., {'_vendor'} to skip vendor metadata).
        """
        self.ignore_keys = ignore_keys or {"_vendor"}

    def diff(
        self,
        old: dict[str, Any],
        new: dict[str, Any],
    ) -> dict[str, Any]:
        """Compute the diff between two parsed configurations.

        Args:
            old: The baseline (old) parsed configuration dict.
            new: The target (new) parsed configuration dict.

        Returns:
            A dict with 'added', 'removed', 'modified', and 'unchanged_keys'.
        """
        return self._diff_dicts(old, new, depth=0)

    def _diff_dicts(
        self, old: dict[str, Any], new: dict[str, Any], depth: int
    ) -> dict[str, Any]:
        """Recursively diff two dicts."""
        result: dict[str, Any] = {
            "added": {},
            "removed": {},
            "modified": {},
            "unchanged_keys": [],
        }

        old_keys = {k for k in old if k not in self.ignore_keys}
        new_keys = {k for k in new if k not in self.ignore_keys}

        # Added keys (in new but not old)
        for key in sorted(new_keys - old_keys):
            result["added"][key] = new[key]

        # Removed keys (in old but not new)
        for key in sorted(old_keys - new_keys):
            result["removed"][key] = old[key]

        # Common keys — check for modifications
        for key in sorted(old_keys & new_keys):
            old_val = old[key]
            new_val = new[key]

            if old_val == new_val:
                result["unchanged_keys"].append(key)
            elif isinstance(old_val, dict) and isinstance(new_val, dict):
                # Recurse into nested dicts
                sub_diff = self._diff_dicts(old_val, new_val, depth + 1)
                if self._has_changes(sub_diff):
                    result["modified"][key] = sub_diff
                else:
                    result["unchanged_keys"].append(key)
            elif isinstance(old_val, list) and isinstance(new_val, list):
                list_diff = self._diff_lists(old_val, new_val)
                if list_diff["added"] or list_diff["removed"]:
                    result["modified"][key] = list_diff
                else:
                    result["unchanged_keys"].append(key)
            else:
                # Scalar value change
                result["modified"][key] = {
                    "old": old_val,
                    "new": new_val,
                }

        # Clean up empty sections
        if not result["added"]:
            del result["added"]
        if not result["removed"]:
            del result["removed"]
        if not result["modified"]:
            del result["modified"]
        if not result["unchanged_keys"]:
            del result["unchanged_keys"]

        return result

    def _diff_lists(
        self, old: list[Any], new: list[Any]
    ) -> dict[str, list[Any]]:
        """Diff two lists, treating them as unordered sets of values."""
        # Convert to comparable form
        old_set = set()
        new_set = set()

        for item in old:
            old_set.add(self._make_hashable(item))
        for item in new:
            new_set.add(self._make_hashable(item))

        added_hashes = new_set - old_set
        removed_hashes = old_set - new_set

        # Map back to original values
        added = [item for item in new if self._make_hashable(item) in added_hashes]
        removed = [item for item in old if self._make_hashable(item) in removed_hashes]

        return {
            "added": added,
            "removed": removed,
        }

    @staticmethod
    def _make_hashable(value: Any) -> Any:
        """Convert a value to a hashable form for set operations."""
        if isinstance(value, dict):
            return tuple(sorted((k, str(v)) for k, v in value.items()))
        if isinstance(value, list):
            return tuple(str(v) for v in value)
        return value

    @staticmethod
    def _has_changes(diff: dict[str, Any]) -> bool:
        """Check if a diff dict contains any actual changes."""
        return bool(
            diff.get("added")
            or diff.get("removed")
            or diff.get("modified")
        )

    def summary(self, diff_result: dict[str, Any]) -> str:
        """Generate a human-readable summary of a diff result.

        Args:
            diff_result: Output from the diff() method.

        Returns:
            Multi-line string summarizing the changes.
        """
        lines: list[str] = []
        self._summarize(diff_result, lines, prefix="")
        if not lines:
            return "No changes detected."
        return "\n".join(lines)

    def _summarize(
        self,
        diff: dict[str, Any],
        lines: list[str],
        prefix: str,
    ) -> None:
        """Recursively build summary lines."""
        if "added" in diff:
            for key, value in diff["added"].items():
                lines.append(f"  + {prefix}{key}: {self._format_value(value)}")

        if "removed" in diff:
            for key, value in diff["removed"].items():
                lines.append(f"  - {prefix}{key}: {self._format_value(value)}")

        if "modified" in diff:
            for key, value in diff["modified"].items():
                if "old" in value and "new" in value:
                    lines.append(
                        f"  ~ {prefix}{key}: "
                        f"{self._format_value(value['old'])} -> "
                        f"{self._format_value(value['new'])}"
                    )
                elif "added" in value and "removed" in value and isinstance(value.get("added"), list):
                    # List diff
                    for item in value.get("added", []):
                        lines.append(f"  + {prefix}{key}: {item}")
                    for item in value.get("removed", []):
                        lines.append(f"  - {prefix}{key}: {item}")
                else:
                    lines.append(f"  ~ {prefix}{key}:")
                    self._summarize(value, lines, prefix=f"  {prefix}{key}/")

    @staticmethod
    def _format_value(value: Any) -> str:
        """Format a value for display in summary."""
        if isinstance(value, dict):
            keys = list(value.keys())
            if len(keys) <= 3:
                return "{" + ", ".join(keys) + "}"
            return "{" + ", ".join(keys[:3]) + f", ... +{len(keys) - 3} more" + "}"
        if isinstance(value, list):
            if len(value) <= 3:
                return str(value)
            return f"[{len(value)} items]"
        return str(value)
