"""Command-line interface for netparse.

Provides commands for parsing, diffing, and detecting network configurations.

Usage::

    netparse parse config.cfg --format json
    netparse parse config.cfg --format yaml --vendor cisco_ios
    netparse diff old.cfg new.cfg
    netparse detect config.cfg
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import click

from netparse.diff import ConfigDiff
from netparse.parser import ConfigParser, Vendor
from netparse.serializers import to_json, to_yaml

logger = logging.getLogger(__name__)

VENDOR_CHOICES = {v.value: v for v in Vendor}


def _setup_logging(verbose: bool) -> None:
    """Configure logging based on verbosity."""
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
    )


@click.group()
@click.version_option(package_name="netparse")
def cli() -> None:
    """netparse — Multi-vendor network configuration parser.

    Parse Cisco IOS, JunOS, and Arista EOS configs into structured JSON/YAML.
    """


@cli.command()
@click.argument("config_file", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--format", "-f",
    "output_format",
    type=click.Choice(["json", "yaml"]),
    default="json",
    help="Output format (default: json)",
)
@click.option(
    "--vendor", "-V",
    type=click.Choice(list(VENDOR_CHOICES.keys())),
    default=None,
    help="Force vendor type (default: auto-detect)",
)
@click.option("--compact", "-c", is_flag=True, help="Compact JSON output (no indentation)")
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
def parse(
    config_file: str,
    output_format: str,
    vendor: str | None,
    compact: bool,
    verbose: bool,
) -> None:
    """Parse a network device configuration file.

    Reads CONFIG_FILE, detects the vendor (or uses --vendor), and outputs
    the structured representation in JSON or YAML.
    """
    _setup_logging(verbose)

    parser = ConfigParser()
    vendor_enum = VENDOR_CHOICES.get(vendor) if vendor else None

    try:
        result = parser.parse_file(config_file, vendor=vendor_enum)
    except Exception as e:
        click.echo(f"Error parsing {config_file}: {e}", err=True)
        sys.exit(1)

    if output_format == "yaml":
        click.echo(to_yaml(result))
    else:
        indent = None if compact else 2
        click.echo(to_json(result, indent=indent))


@cli.command()
@click.argument("old_file", type=click.Path(exists=True, dir_okay=False))
@click.argument("new_file", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--format", "-f",
    "output_format",
    type=click.Choice(["json", "yaml", "text"]),
    default="text",
    help="Output format (default: text summary)",
)
@click.option(
    "--vendor", "-V",
    type=click.Choice(list(VENDOR_CHOICES.keys())),
    default=None,
    help="Force vendor type for both files",
)
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
def diff(
    old_file: str,
    new_file: str,
    output_format: str,
    vendor: str | None,
    verbose: bool,
) -> None:
    """Diff two network device configuration files.

    Compares OLD_FILE and NEW_FILE, showing additions, removals,
    and modifications.
    """
    _setup_logging(verbose)

    parser = ConfigParser()
    differ = ConfigDiff()
    vendor_enum = VENDOR_CHOICES.get(vendor) if vendor else None

    try:
        old_config = parser.parse_file(old_file, vendor=vendor_enum)
        new_config = parser.parse_file(new_file, vendor=vendor_enum)
    except Exception as e:
        click.echo(f"Error parsing configs: {e}", err=True)
        sys.exit(1)

    result = differ.diff(old_config, new_config)

    if output_format == "text":
        summary = differ.summary(result)
        click.echo(f"--- {old_file}")
        click.echo(f"+++ {new_file}")
        click.echo(summary)
    elif output_format == "yaml":
        click.echo(to_yaml(result))
    else:
        click.echo(to_json(result))


@cli.command()
@click.argument("config_file", type=click.Path(exists=True, dir_okay=False))
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
def detect(config_file: str, verbose: bool) -> None:
    """Detect the vendor type of a configuration file.

    Reads CONFIG_FILE and reports the detected vendor.
    """
    _setup_logging(verbose)

    parser = ConfigParser()
    try:
        text = Path(config_file).read_text(encoding="utf-8")
        vendor = parser.detect_vendor(text)
        click.echo(vendor.value)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
