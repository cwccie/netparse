"""Cisco IOS configuration parser.

Cisco IOS configs use indentation-based hierarchy:
- Lines with no leading whitespace are top-level commands or section headers
- Indented lines belong to the preceding section header
- Sections like 'interface', 'router', 'ip access-list' create named blocks
- The '!' character is used as a section separator (ignored in parsing)
- 'end' marks the end of configuration
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Section headers that create named blocks: "keyword <name>"
# The name becomes the key, and child lines become the value list/dict.
NAMED_SECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^(interface)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(router)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(ip access-list)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(ip prefix-list)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(route-map)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(line)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(vlan)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(class-map)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(policy-map)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(crypto)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(aaa)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(key chain)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(ip vrf)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(vrf definition)\s+(.+)$", re.IGNORECASE),
]


class CiscoIOSParser:
    """Parser for Cisco IOS-style indentation-based configurations."""

    def parse(self, text: str) -> dict[str, Any]:
        """Parse a Cisco IOS configuration into a structured dict.

        Returns a dict where:
        - Top-level simple commands become {"_globals": ["cmd1", "cmd2", ...]}
        - Named sections become {"interface": {"GigabitEthernet0/0": {"commands": [...]}}}
        - Nested indentation is preserved as sub-sections
        """
        lines = text.splitlines()
        result: dict[str, Any] = {"_vendor": "cisco_ios", "_globals": []}
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # Skip empty lines, comment separators, and 'end'
            if not stripped or stripped == "!" or stripped.lower() == "end":
                i += 1
                continue

            # Check if this is a top-level line (no indentation)
            if not line[0].isspace():
                # Check if it's a named section header
                section_match = self._match_section(stripped)
                if section_match:
                    section_type, section_name = section_match
                    # Collect indented child lines
                    children, consumed = self._collect_children(lines, i + 1)
                    if section_type not in result:
                        result[section_type] = {}
                    result[section_type][section_name] = self._parse_children(children)
                    i += 1 + consumed
                else:
                    # Top-level command (hostname, service, etc.)
                    result["_globals"].append(stripped)
                    i += 1
            else:
                # Indented line without a parent — treat as global
                result["_globals"].append(stripped)
                i += 1

        if not result["_globals"]:
            del result["_globals"]

        return result

    def _match_section(self, line: str) -> tuple[str, str] | None:
        """Check if a line matches a known named section pattern."""
        for pattern in NAMED_SECTION_PATTERNS:
            m = pattern.match(line)
            if m:
                return m.group(1).lower(), m.group(2).strip()
        return None

    def _collect_children(self, lines: list[str], start: int) -> tuple[list[str], int]:
        """Collect all indented child lines following a section header.

        Returns (child_lines_with_original_indent, number_of_lines_consumed).
        """
        children: list[str] = []
        i = start
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # Stop at empty/separator lines only if the NEXT non-empty line
            # is not indented (i.e., we've reached a new top-level section)
            if not stripped or stripped == "!":
                # Look ahead for more indented content
                j = i + 1
                while j < len(lines) and (not lines[j].strip() or lines[j].strip() == "!"):
                    j += 1
                if j < len(lines) and lines[j][0:1].isspace():
                    # More indented content follows — include separator
                    children.append(line)
                    i += 1
                    continue
                else:
                    # End of this section
                    break

            # If line has no indentation, it's a new top-level entry
            if line and not line[0].isspace():
                break

            children.append(line)
            i += 1

        return children, i - start

    def _parse_children(self, lines: list[str]) -> dict[str, Any]:
        """Parse child lines into a structured dict.

        Simple children become a "commands" list.
        Sub-sections with their own children become nested dicts.
        """
        result: dict[str, Any] = {"commands": []}

        if not lines:
            return result

        # Determine the base indentation level
        base_indent = None
        for line in lines:
            if line.strip() and line.strip() != "!":
                base_indent = len(line) - len(line.lstrip())
                break

        if base_indent is None:
            return result

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped or stripped == "!":
                i += 1
                continue

            current_indent = len(line) - len(line.lstrip())

            if current_indent == base_indent:
                # Check if the NEXT non-empty line is more indented (sub-section)
                has_children = False
                j = i + 1
                while j < len(lines):
                    next_stripped = lines[j].strip()
                    if next_stripped and next_stripped != "!":
                        next_indent = len(lines[j]) - len(lines[j].lstrip())
                        if next_indent > current_indent:
                            has_children = True
                        break
                    j += 1

                if has_children:
                    # This line is a sub-section header
                    sub_children: list[str] = []
                    k = i + 1
                    while k < len(lines):
                        sub_line = lines[k]
                        sub_stripped = sub_line.strip()
                        if sub_stripped and sub_stripped != "!":
                            sub_indent = len(sub_line) - len(sub_line.lstrip())
                            if sub_indent <= current_indent:
                                break
                        sub_children.append(sub_line)
                        k += 1
                    result[stripped] = self._parse_children(sub_children)
                    i = k
                else:
                    result["commands"].append(stripped)
                    i += 1
            else:
                # Deeper indentation without being detected as sub-section child
                result["commands"].append(stripped)
                i += 1

        if not result["commands"]:
            del result["commands"]

        return result
