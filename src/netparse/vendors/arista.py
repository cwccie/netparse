"""Arista EOS configuration parser.

Arista EOS configs are structurally similar to Cisco IOS (indentation-based),
but include EOS-specific commands and section types:
- 'management api http-commands', 'management ssh'
- 'daemon' blocks
- 'monitor' blocks
- 'ip routing vrf' syntax
- MLAG, VXLAN, BGP EVPN extensions
- 'spanning-tree mode' variants (mstp, rstp, rapid-pvst)

This parser extends the Cisco IOS parser with additional EOS-aware section patterns.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from netparse.vendors.cisco import CiscoIOSParser

logger = logging.getLogger(__name__)

# Additional section patterns specific to Arista EOS
EOS_SECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^(management api)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(management)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(daemon)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(monitor)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(ip routing vrf)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(peer-filter)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(prefix-list)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(hardware tcam)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(mac access-list)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(mlag)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(interface)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(router)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(ip access-list)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(ip prefix-list)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(route-map)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(line)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(vlan)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(class-map)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(policy-map)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(vrf instance)\s+(.+)$", re.IGNORECASE),
]


class AristaParser(CiscoIOSParser):
    """Parser for Arista EOS configurations.

    Extends CiscoIOSParser with EOS-specific section awareness.
    """

    def parse(self, text: str) -> dict[str, Any]:
        """Parse an Arista EOS configuration."""
        result = super().parse(text)
        result["_vendor"] = "arista_eos"
        return result

    def _match_section(self, line: str) -> tuple[str, str] | None:
        """Check EOS-specific patterns first, then fall back to IOS patterns."""
        for pattern in EOS_SECTION_PATTERNS:
            m = pattern.match(line)
            if m:
                return m.group(1).lower(), m.group(2).strip()
        # Fall back to base IOS patterns
        return super()._match_section(line)
