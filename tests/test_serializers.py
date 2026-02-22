"""Tests for JSON and YAML serialization."""

from __future__ import annotations

import json

import yaml

from netparse import ConfigParser, from_json, from_yaml, to_json, to_yaml


class TestJsonSerialization:
    """Test JSON output and roundtrip."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_to_json_returns_string(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        output = to_json(result)
        assert isinstance(output, str)

    def test_to_json_is_valid(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        output = to_json(result)
        parsed = json.loads(output)
        assert isinstance(parsed, dict)
        assert parsed["_vendor"] == "cisco_ios"

    def test_to_json_compact(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        compact = to_json(result, indent=None)
        assert "\n" not in compact

    def test_to_json_sorted_keys(self) -> None:
        data = {"z_key": 1, "a_key": 2, "m_key": 3}
        output = to_json(data, sort_keys=True)
        parsed = json.loads(output)
        keys = list(parsed.keys())
        assert keys == sorted(keys)

    def test_roundtrip_json(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        json_str = to_json(result)
        roundtrip = from_json(json_str)
        assert roundtrip == result

    def test_from_json_non_object_raises(self) -> None:
        import pytest
        with pytest.raises(ValueError, match="object"):
            from_json("[1, 2, 3]")

    def test_junos_to_json(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        output = to_json(result)
        parsed = json.loads(output)
        assert parsed["_vendor"] == "junos"
        assert "system" in parsed

    def test_arista_to_json(self, arista_eos_config: str) -> None:
        result = self.parser.parse(arista_eos_config)
        output = to_json(result)
        parsed = json.loads(output)
        assert parsed["_vendor"] == "arista_eos"


class TestYamlSerialization:
    """Test YAML output and roundtrip."""

    def setup_method(self) -> None:
        self.parser = ConfigParser()

    def test_to_yaml_returns_string(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        output = to_yaml(result)
        assert isinstance(output, str)

    def test_to_yaml_is_valid(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        output = to_yaml(result)
        parsed = yaml.safe_load(output)
        assert isinstance(parsed, dict)
        assert parsed["_vendor"] == "cisco_ios"

    def test_roundtrip_yaml(self, cisco_ios_config: str) -> None:
        result = self.parser.parse(cisco_ios_config)
        yaml_str = to_yaml(result)
        roundtrip = from_yaml(yaml_str)
        assert roundtrip == result

    def test_from_yaml_non_mapping_raises(self) -> None:
        import pytest
        with pytest.raises(ValueError, match="mapping"):
            from_yaml("- item1\n- item2\n")

    def test_junos_to_yaml(self, junos_config: str) -> None:
        result = self.parser.parse(junos_config)
        output = to_yaml(result)
        parsed = yaml.safe_load(output)
        assert parsed["_vendor"] == "junos"

    def test_flow_style(self) -> None:
        data = {"simple": {"key": "value"}}
        output = to_yaml(data, default_flow_style=True)
        assert isinstance(output, str)
        parsed = yaml.safe_load(output)
        assert parsed == data
