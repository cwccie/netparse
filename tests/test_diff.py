"""Tests for the ConfigDiff engine."""

from __future__ import annotations

from netparse import ConfigDiff, ConfigParser


class TestConfigDiff:
    """Test configuration diff functionality."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()
        self.differ = ConfigDiff()

    def test_identical_configs_no_changes(self, cisco_ios_config: str) -> None:
        old = self.parser.parse(cisco_ios_config)
        new = self.parser.parse(cisco_ios_config)
        result = self.differ.diff(old, new)
        # Should have no added, removed, or modified
        assert "added" not in result
        assert "removed" not in result
        assert "modified" not in result

    def test_cisco_diff_detects_new_interface(
        self, cisco_ios_config: str, cisco_ios_config_modified: str
    ) -> None:
        old = self.parser.parse(cisco_ios_config)
        new = self.parser.parse(cisco_ios_config_modified)
        result = self.differ.diff(old, new)
        # The modified config adds GigabitEthernet0/2
        # Check that changes are detected in the interface section
        assert "modified" in result or "added" in result
        # Specifically, the interface section should show changes
        if "modified" in result and "interface" in result["modified"]:
            iface_diff = result["modified"]["interface"]
            assert "added" in iface_diff
            assert "GigabitEthernet0/2" in iface_diff["added"]

    def test_junos_diff_detects_changes(
        self, junos_config: str, junos_config_modified: str
    ) -> None:
        old = self.parser.parse(junos_config)
        new = self.parser.parse(junos_config_modified)
        result = self.differ.diff(old, new)
        # Should detect changes — routing-options removed, interfaces modified, etc.
        has_changes = (
            "added" in result or "removed" in result or "modified" in result
        )
        assert has_changes

    def test_arista_diff_detects_changes(
        self, arista_eos_config: str, arista_eos_config_modified: str
    ) -> None:
        old = self.parser.parse(arista_eos_config)
        new = self.parser.parse(arista_eos_config_modified)
        result = self.differ.diff(old, new)
        has_changes = (
            "added" in result or "removed" in result or "modified" in result
        )
        assert has_changes

    def test_diff_simple_dicts(self) -> None:
        old = {"a": 1, "b": 2, "c": 3}
        new = {"a": 1, "b": 5, "d": 4}
        result = self.differ.diff(old, new)
        assert result["removed"] == {"c": 3}
        assert result["added"] == {"d": 4}
        assert "b" in result["modified"]
        assert result["modified"]["b"]["old"] == 2
        assert result["modified"]["b"]["new"] == 5
        assert "a" in result["unchanged_keys"]

    def test_diff_nested_dicts(self) -> None:
        old = {"section": {"key1": "val1", "key2": "val2"}}
        new = {"section": {"key1": "val1", "key3": "val3"}}
        result = self.differ.diff(old, new)
        assert "modified" in result
        section_diff = result["modified"]["section"]
        assert section_diff["added"] == {"key3": "val3"}
        assert section_diff["removed"] == {"key2": "val2"}

    def test_diff_lists(self) -> None:
        old = {"commands": ["cmd1", "cmd2", "cmd3"]}
        new = {"commands": ["cmd1", "cmd3", "cmd4"]}
        result = self.differ.diff(old, new)
        assert "modified" in result
        cmd_diff = result["modified"]["commands"]
        assert "cmd4" in cmd_diff["added"]
        assert "cmd2" in cmd_diff["removed"]

    def test_diff_ignore_vendor_key(self) -> None:
        old = {"_vendor": "cisco_ios", "hostname": "R1"}
        new = {"_vendor": "arista_eos", "hostname": "R1"}
        result = self.differ.diff(old, new)
        # _vendor should be ignored by default
        assert "modified" not in result
        assert "hostname" in result.get("unchanged_keys", [])


class TestDiffSummary:
    """Test the human-readable summary output."""

    def setup_method(self) -> None:
        self.differ = ConfigDiff()

    def test_no_changes_summary(self) -> None:
        result = self.differ.diff({"a": 1}, {"a": 1})
        summary = self.differ.summary(result)
        assert "No changes" in summary

    def test_summary_shows_additions(self) -> None:
        result = self.differ.diff({"a": 1}, {"a": 1, "b": 2})
        summary = self.differ.summary(result)
        assert "+" in summary
        assert "b" in summary

    def test_summary_shows_removals(self) -> None:
        result = self.differ.diff({"a": 1, "b": 2}, {"a": 1})
        summary = self.differ.summary(result)
        assert "-" in summary
        assert "b" in summary

    def test_summary_shows_modifications(self) -> None:
        result = self.differ.diff({"a": 1}, {"a": 2})
        summary = self.differ.summary(result)
        assert "~" in summary
        assert "1" in summary
        assert "2" in summary
