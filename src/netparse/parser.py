"""Main configuration parser with automatic vendor detection.

This module provides the primary public API for netparse. The ConfigParser
class automatically detects the vendor from configuration content and
dispatches to the appropriate vendor-specific parser.
"""

from __future__ import annotations

import logging
import re
from enum import Enum
from pathlib import Path
from typing import Any

from netparse.vendors.arista import AristaParser
from netparse.vendors.cisco import CiscoIOSParser
from netparse.vendors.junos import JunosParser

logger = logging.getLogger(__name__)


class Vendor(Enum):
    """Supported network device vendors."""

    CISCO_IOS = "cisco_ios"
    JUNOS = "junos"
    ARISTA_EOS = "arista_eos"


# Detection heuristics — order matters (more specific checks first)
_JUNOS_INDICATORS = [
    re.compile(r"^\s*system\s*\{", re.MULTILINE),
    re.compile(r"^\s*interfaces\s*\{", re.MULTILINE),
    re.compile(r"^\s*protocols\s*\{", re.MULTILINE),
    re.compile(r"^\s*routing-options\s*\{", re.MULTILINE),
    re.compile(r"^\s*firewall\s*\{", re.MULTILINE),
    re.compile(r";\s*$", re.MULTILINE),  # semicolons at end of lines
]

_ARISTA_INDICATORS = [
    re.compile(r"^management api http-commands", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^management ssh", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^daemon\s+", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^vrf instance\s+", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^interface Vxlan", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^interface Loopback", re.MULTILINE | re.IGNORECASE),
    re.compile(r"Arista", re.IGNORECASE),
    re.compile(r"^switchport mode\s+", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^mlag\s+", re.MULTILINE | re.IGNORECASE),
]

_CISCO_INDICATORS = [
    re.compile(r"^version \d+\.\d+", re.MULTILINE),
    re.compile(r"^hostname\s+", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^interface\s+(GigabitEthernet|FastEthernet|Serial|Loopback|Tunnel|Vlan)", re.MULTILINE),
    re.compile(r"^router\s+(ospf|bgp|eigrp|rip|isis)", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^ip route\s+", re.MULTILINE),
    re.compile(r"^service\s+", re.MULTILINE),
    re.compile(r"^no service\s+", re.MULTILINE),
    re.compile(r"^line (con|vty|aux)\s+", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^!\s*$", re.MULTILINE),  # IOS section separator
]


class ConfigParser:
    """Multi-vendor network configuration parser.

    Automatically detects the vendor type and parses the configuration
    into a structured dictionary.

    Usage::

        parser = ConfigParser()
        result = parser.parse(config_text)
        # result is a dict with '_vendor' key and structured config data

        # Or force a specific vendor:
        result = parser.parse(config_text, vendor=Vendor.JUNOS)

        # Parse from file:
        result = parser.parse_file("/path/to/config.cfg")
    """

    def __init__(self) -> None:
        self._parsers: dict[Vendor, Any] = {
            Vendor.CISCO_IOS: CiscoIOSParser(),
            Vendor.JUNOS: JunosParser(),
            Vendor.ARISTA_EOS: AristaParser(),
        }

    def detect_vendor(self, text: str) -> Vendor:
        """Detect the vendor type from configuration text.

        Uses heuristic pattern matching. JunOS is checked first (curly braces
        are distinctive), then Arista-specific keywords, then Cisco IOS as default.

        Args:
            text: Raw configuration text.

        Returns:
            The detected Vendor enum value.

        Raises:
            ValueError: If the configuration text is empty.
        """
        if not text or not text.strip():
            raise ValueError("Cannot detect vendor from empty configuration")

        # Score each vendor
        scores: dict[Vendor, int] = {v: 0 for v in Vendor}

        for pattern in _JUNOS_INDICATORS:
            if pattern.search(text):
                scores[Vendor.JUNOS] += 1

        for pattern in _ARISTA_INDICATORS:
            if pattern.search(text):
                scores[Vendor.ARISTA_EOS] += 1

        for pattern in _CISCO_INDICATORS:
            if pattern.search(text):
                scores[Vendor.CISCO_IOS] += 1

        # JunOS is very distinctive — curly braces + semicolons
        # If we see significant brace usage, it's almost certainly JunOS
        brace_count = text.count("{") + text.count("}")
        if brace_count >= 4:
            scores[Vendor.JUNOS] += 3

        # Bang separators are very Cisco/Arista
        bang_lines = len(re.findall(r"^!\s*$", text, re.MULTILINE))
        if bang_lines >= 2:
            scores[Vendor.CISCO_IOS] += 2
            scores[Vendor.ARISTA_EOS] += 1

        best = max(scores, key=lambda v: scores[v])

        # If Arista and Cisco are tied or close, and there are Arista-specific
        # keywords, prefer Arista
        if (
            scores[Vendor.ARISTA_EOS] > 0
            and scores[Vendor.ARISTA_EOS] >= scores[Vendor.CISCO_IOS]
        ):
            best = Vendor.ARISTA_EOS

        logger.debug(
            "Vendor detection scores: %s -> selected %s",
            {v.value: s for v, s in scores.items()},
            best.value,
        )

        return best

    def parse(
        self,
        text: str,
        vendor: Vendor | None = None,
    ) -> dict[str, Any]:
        """Parse a network device configuration into a structured dict.

        Args:
            text: Raw configuration text.
            vendor: Force a specific vendor parser. If None, auto-detects.

        Returns:
            Structured dict representation of the configuration.
            Always includes a '_vendor' key identifying the detected/forced vendor.

        Raises:
            ValueError: If text is empty or vendor is unsupported.
        """
        if not text or not text.strip():
            raise ValueError("Configuration text is empty")

        if vendor is None:
            vendor = self.detect_vendor(text)

        parser = self._parsers.get(vendor)
        if parser is None:
            raise ValueError(f"Unsupported vendor: {vendor}")

        logger.info("Parsing configuration as %s", vendor.value)
        return parser.parse(text)

    def parse_file(
        self,
        path: str | Path,
        vendor: Vendor | None = None,
        encoding: str = "utf-8",
    ) -> dict[str, Any]:
        """Parse a configuration file.

        Args:
            path: Path to the configuration file.
            vendor: Force a specific vendor. If None, auto-detects.
            encoding: File encoding. Defaults to utf-8.

        Returns:
            Structured dict representation of the configuration.
        """
        path = Path(path)
        logger.info("Reading configuration file: %s", path)
        text = path.read_text(encoding=encoding)
        return self.parse(text, vendor=vendor)
