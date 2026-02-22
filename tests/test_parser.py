"""Tests for the ConfigParser and vendor detection."""

from __future__ import annotations

import pytest

from netparse import ConfigParser, Vendor


class TestVendorDetection:
    """Test automatic vendor detection."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_detect_cisco_ios(self, cisco_ios_config: str) -> None:
        vendor = self.parser.detect_vendor(cisco_ios_config)
        assert vendor == Vendor.CISCO_IOS

    def test_detect_junos(self, junos_config: str) -> None:
        vendor = self.parser.detect_vendor(junos_config)
        assert vendor == Vendor.JUNOS

    def test_detect_arista_eos(self, arista_eos_config: str) -> None:
        vendor = self.parser.detect_vendor(arista_eos_config)
        assert vendor == Vendor.ARISTA_EOS

    def test_detect_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            self.parser.detect_vendor("")

    def test_detect_whitespace_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            self.parser.detect_vendor("   \n  \n  ")


class TestCiscoIOSParsing:
    """Test Cisco IOS config parsing."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_parses_without_error(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert isinstance(result, dict)

    def test_vendor_tag(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert result["_vendor"] == "cisco_ios"

    def test_globals_present(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert "_globals" in result
        globals_list = result["_globals"]
        assert any("hostname CORE-RTR-01" in g for g in globals_list)

    def test_interfaces_parsed(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert "interface" in result
        ifaces = result["interface"]
        assert "GigabitEthernet0/0" in ifaces
        assert "GigabitEthernet0/1" in ifaces
        assert "Loopback0" in ifaces

    def test_interface_commands(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        ge00 = result["interface"]["GigabitEthernet0/0"]
        assert "commands" in ge00
        commands = ge00["commands"]
        assert any("192.168.1.1" in c for c in commands)
        assert any("description" in c for c in commands)

    def test_router_ospf_parsed(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert "router" in result
        assert "ospf 1" in result["router"]
        ospf = result["router"]["ospf 1"]
        assert "commands" in ospf
        assert any("router-id" in c for c in ospf["commands"])

    def test_router_bgp_parsed(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert "bgp 65001" in result["router"]

    def test_access_list_parsed(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert "ip access-list" in result
        assert "extended MGMT-ACCESS" in result["ip access-list"]

    def test_line_sections(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        assert "line" in result
        assert "con 0" in result["line"]
        assert "vty 0 4" in result["line"]

    def test_forced_vendor(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config, vendor=Vendor.CISCO_IOS)
        assert result["_vendor"] == "cisco_ios"

    def test_static_route_in_globals(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        globals_list = result.get("_globals", [])
        assert any("ip route" in g for g in globals_list)


class TestJunosParsing:
    """Test JunOS config parsing."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_parses_without_error(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert isinstance(result, dict)

    def test_vendor_tag(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert result["_vendor"] == "junos"

    def test_system_block(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert "system" in result
        system = result["system"]
        assert system.get("host-name") == "edge-rtr-01"
        assert system.get("domain-name") == "example.com"

    def test_interfaces_block(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert "interface" in result or "interfaces" in result
        # JunOS uses 'interfaces' as a top-level block, which becomes a key
        ifaces = result.get("interfaces", result.get("interface", {}))
        # ge-0/0/0 should be nested under interfaces
        assert "ge-0/0/0" in ifaces or any("ge-0/0/0" in str(v) for v in ifaces.values())

    def test_routing_options(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert "routing-options" in result
        ro = result["routing-options"]
        assert ro.get("router-id") == "10.0.0.1"
        assert ro.get("autonomous-system") == "65001"

    def test_protocols_block(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert "protocols" in result
        protocols = result["protocols"]
        assert "ospf" in protocols
        assert "bgp" in protocols

    def test_firewall_block(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        assert "firewall" in result

    def test_nested_services(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        system = result["system"]
        assert "services" in system
        services = system["services"]
        assert "ssh" in services or "netconf" in services

    def test_forced_vendor(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config, vendor=Vendor.JUNOS)
        assert result["_vendor"] == "junos"


class TestAristaEOSParsing:
    """Test Arista EOS config parsing."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_parses_without_error(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        assert isinstance(result, dict)

    def test_vendor_tag(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        assert result["_vendor"] == "arista_eos"

    def test_interfaces_parsed(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        assert "interface" in result
        ifaces = result["interface"]
        assert "Ethernet1" in ifaces
        assert "Ethernet2" in ifaces
        assert "Loopback0" in ifaces
        assert "Vxlan1" in ifaces

    def test_vrf_instance(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        assert "vrf instance" in result
        assert "MGMT" in result["vrf instance"]

    def test_management_api(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        assert "management api" in result or "management" in result

    def test_router_bgp(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        assert "router" in result
        assert "bgp 65101" in result["router"]

    def test_vxlan_commands(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        vxlan = result["interface"]["Vxlan1"]
        assert "commands" in vxlan
        assert any("vxlan" in c for c in vxlan["commands"])

    def test_forced_vendor(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config, vendor=Vendor.ARISTA_EOS)
        assert result["_vendor"] == "arista_eos"


class TestParserEdgeCases:
    """Test edge cases and error handling."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_empty_config_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            self.parser.parse("")

    def test_none_config_raises(self) -> None:
        with pytest.raises(ValueError):
            self.parser.parse(None)  # type: ignore[arg-type]

    def test_minimal_cisco_config(self) -> None:
        config = "hostname Router1\n!\nend\n"
        result = self.parser.parse(config, vendor=Vendor.CISCO_IOS)
        assert result["_vendor"] == "cisco_ios"
        assert any("hostname Router1" in g for g in result.get("_globals", []))

    def test_minimal_junos_config(self) -> None:
        config = "system {\n    host-name router1;\n}\n"
        result = self.parser.parse(config, vendor=Vendor.JUNOS)
        assert result["_vendor"] == "junos"
        assert "system" in result

    def test_parse_file_nonexistent(self) -> None:
        with pytest.raises(FileNotFoundError):
            self.parser.parse_file("/nonexistent/config.cfg")

    def test_parse_file_works(self, tmp_path, cisco_ios_config: str) -> None:
        cfg_file = tmp_path / "test.cfg"
        cfg_file.write_text(cisco_ios_config)
        result = self.parser.parse_file(str(cfg_file))
        assert result["_vendor"] == "cisco_ios"
        assert "interface" in result
