"""Smoke tests for the netparse CLI."""

from __future__ import annotations

import json

from click.testing import CliRunner

from netparse.cli import cli


class TestCLIParse:
    """Test the 'parse' command."""

    def setup_method(self) -> None:
        self.runner = CliRunner()

    def test_parse_cisco_json(self, tmp_path, cisco_ios_config: str) -> None:
        cfg = tmp_path / "cisco.cfg"
        cfg.write_text(cisco_ios_config)
        result = self.runner.invoke(cli, ["parse", str(cfg)])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["_vendor"] == "cisco_ios"

    def test_parse_junos_json(self, tmp_path, junos_config: str) -> None:
        cfg = tmp_path / "junos.cfg"
        cfg.write_text(junos_config)
        result = self.runner.invoke(cli, ["parse", str(cfg)])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["_vendor"] == "junos"

    def test_parse_arista_json(self, tmp_path, arista_eos_config: str) -> None:
        cfg = tmp_path / "arista.cfg"
        cfg.write_text(arista_eos_config)
        result = self.runner.invoke(cli, ["parse", str(cfg)])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["_vendor"] == "arista_eos"

    def test_parse_yaml_output(self, tmp_path, cisco_ios_config: str) -> None:
        cfg = tmp_path / "cisco.cfg"
        cfg.write_text(cisco_ios_config)
        result = self.runner.invoke(cli, ["parse", str(cfg), "--format", "yaml"])
        assert result.exit_code == 0
        assert "_vendor:" in result.output

    def test_parse_compact_json(self, tmp_path, cisco_ios_config: str) -> None:
        cfg = tmp_path / "cisco.cfg"
        cfg.write_text(cisco_ios_config)
        result = self.runner.invoke(cli, ["parse", str(cfg), "--compact"])
        assert result.exit_code == 0
        # Compact JSON should be a single line (mostly)
        lines = [line for line in result.output.strip().split("\n") if line.strip()]
        assert len(lines) == 1

    def test_parse_forced_vendor(self, tmp_path, cisco_ios_config: str) -> None:
        cfg = tmp_path / "cisco.cfg"
        cfg.write_text(cisco_ios_config)
        result = self.runner.invoke(
            cli, ["parse", str(cfg), "--vendor", "cisco_ios"]
        )
        assert result.exit_code == 0

    def test_parse_nonexistent_file(self) -> None:
        result = self.runner.invoke(cli, ["parse", "/nonexistent/file.cfg"])
        assert result.exit_code != 0


class TestCLIDiff:
    """Test the 'diff' command."""

    def setup_method(self) -> None:
        self.runner = CliRunner()

    def test_diff_text(
        self, tmp_path, cisco_ios_config: str, cisco_ios_config_modified: str
    ) -> None:
        old = tmp_path / "old.cfg"
        new = tmp_path / "new.cfg"
        old.write_text(cisco_ios_config)
        new.write_text(cisco_ios_config_modified)
        result = self.runner.invoke(cli, ["diff", str(old), str(new)])
        assert result.exit_code == 0
        assert "---" in result.output
        assert "+++" in result.output

    def test_diff_json(
        self, tmp_path, cisco_ios_config: str, cisco_ios_config_modified: str
    ) -> None:
        old = tmp_path / "old.cfg"
        new = tmp_path / "new.cfg"
        old.write_text(cisco_ios_config)
        new.write_text(cisco_ios_config_modified)
        result = self.runner.invoke(
            cli, ["diff", str(old), str(new), "--format", "json"]
        )
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert isinstance(parsed, dict)

    def test_diff_identical(self, tmp_path, cisco_ios_config: str) -> None:
        f1 = tmp_path / "a.cfg"
        f2 = tmp_path / "b.cfg"
        f1.write_text(cisco_ios_config)
        f2.write_text(cisco_ios_config)
        result = self.runner.invoke(cli, ["diff", str(f1), str(f2)])
        assert result.exit_code == 0
        assert "No changes" in result.output


class TestCLIDetect:
    """Test the 'detect' command."""

    def setup_method(self) -> None:
        self.runner = CliRunner()

    def test_detect_cisco(self, tmp_path, cisco_ios_config: str) -> None:
        cfg = tmp_path / "cisco.cfg"
        cfg.write_text(cisco_ios_config)
        result = self.runner.invoke(cli, ["detect", str(cfg)])
        assert result.exit_code == 0
        assert "cisco_ios" in result.output

    def test_detect_junos(self, tmp_path, junos_config: str) -> None:
        cfg = tmp_path / "junos.cfg"
        cfg.write_text(junos_config)
        result = self.runner.invoke(cli, ["detect", str(cfg)])
        assert result.exit_code == 0
        assert "junos" in result.output

    def test_detect_arista(self, tmp_path, arista_eos_config: str) -> None:
        cfg = tmp_path / "arista.cfg"
        cfg.write_text(arista_eos_config)
        result = self.runner.invoke(cli, ["detect", str(cfg)])
        assert result.exit_code == 0
        assert "arista_eos" in result.output


class TestCLIHelp:
    """Test help output."""

    def setup_method(self) -> None:
        self.runner = CliRunner()

    def test_main_help(self) -> None:
        result = self.runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "netparse" in result.output

    def test_parse_help(self) -> None:
        result = self.runner.invoke(cli, ["parse", "--help"])
        assert result.exit_code == 0

    def test_diff_help(self) -> None:
        result = self.runner.invoke(cli, ["diff", "--help"])
        assert result.exit_code == 0

    def test_detect_help(self) -> None:
        result = self.runner.invoke(cli, ["detect", "--help"])
        assert result.exit_code == 0
