# netparse

[![CI](https://github.com/cwccie/netparse/actions/workflows/ci.yml/badge.svg)](https://github.com/cwccie/netparse/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

**Parse Cisco IOS, JunOS, and Arista EOS network device configurations into structured JSON/YAML with diff support.** Network engineers spend too much time manually comparing configs and writing brittle regex parsers — netparse gives you a clean structured representation you can actually work with programmatically.

## Install

```bash
pip install netparse
```

Or from source:

```bash
git clone https://github.com/cwccie/netparse.git
cd netparse
pip install -e ".[dev]"
```

## Quick Start

### Python API

```python
from netparse import ConfigParser, ConfigDiff, to_json, to_yaml

# Parse a Cisco IOS config (vendor auto-detected)
parser = ConfigParser()
config = parser.parse(open("router.cfg").read())

# Structured output
print(to_json(config, indent=2))
# {
#   "_vendor": "cisco_ios",
#   "_globals": ["hostname CORE-RTR-01", "ip cef", ...],
#   "interface": {
#     "GigabitEthernet0/0": {
#       "commands": ["description Uplink to Distribution", "ip address 192.168.1.1 255.255.255.252", ...]
#     },
#     ...
#   },
#   "router": {
#     "ospf 1": {"commands": ["router-id 10.0.0.1", ...]},
#     "bgp 65001": {"commands": [...]}
#   }
# }

# Or YAML
print(to_yaml(config))

# Force a specific vendor
config = parser.parse(text, vendor=Vendor.JUNOS)

# Parse from file
config = parser.parse_file("/etc/network/router.cfg")
```

### Diff Two Configs

```python
from netparse import ConfigParser, ConfigDiff

parser = ConfigParser()
old = parser.parse_file("router-before.cfg")
new = parser.parse_file("router-after.cfg")

differ = ConfigDiff()
changes = differ.diff(old, new)

# Structured diff
# {
#   "added": {"interface": {"GigabitEthernet0/2": {...}}},
#   "removed": {},
#   "modified": {"interface": {"GigabitEthernet0/0": {...}}},
#   "unchanged_keys": ["_globals", "line", ...]
# }

# Human-readable summary
print(differ.summary(changes))
```

### CLI Usage

```bash
# Parse a config to JSON
netparse parse router.cfg

# Parse to YAML
netparse parse router.cfg --format yaml

# Force vendor detection
netparse parse switch.cfg --vendor arista_eos

# Compact JSON
netparse parse router.cfg --compact

# Detect vendor type
netparse detect router.cfg
# cisco_ios

# Diff two configs
netparse diff old-router.cfg new-router.cfg

# Diff as JSON
netparse diff old.cfg new.cfg --format json

# Verbose/debug output
netparse parse router.cfg -v
```

### Docker

```bash
docker build -t netparse .
docker run -v $(pwd):/data netparse parse /data/router.cfg
docker run -v $(pwd):/data netparse diff /data/old.cfg /data/new.cfg
```

## API Reference

### `ConfigParser`

The main entry point for parsing configurations.

| Method | Description |
|--------|-------------|
| `parse(text, vendor=None)` | Parse config text. Auto-detects vendor unless specified. |
| `parse_file(path, vendor=None)` | Parse a config file from disk. |
| `detect_vendor(text)` | Detect vendor from config text. Returns `Vendor` enum. |

### `ConfigDiff`

Computes structured diffs between two parsed configs.

| Method | Description |
|--------|-------------|
| `diff(old, new)` | Returns dict with `added`, `removed`, `modified`, `unchanged_keys`. |
| `summary(diff_result)` | Returns human-readable multi-line summary string. |

### `Vendor` Enum

| Value | Description |
|-------|-------------|
| `Vendor.CISCO_IOS` | Cisco IOS (indentation-based) |
| `Vendor.JUNOS` | Juniper JunOS (curly-brace blocks) |
| `Vendor.ARISTA_EOS` | Arista EOS (IOS-like with EOS extensions) |

### Serializers

| Function | Description |
|----------|-------------|
| `to_json(data, indent=2, sort_keys=False)` | Serialize to JSON string |
| `to_yaml(data, default_flow_style=False)` | Serialize to YAML string |
| `from_json(text)` | Deserialize JSON string to dict |
| `from_yaml(text)` | Deserialize YAML string to dict |

## Supported Config Formats

### Cisco IOS
- Indentation-based hierarchy
- Sections: `interface`, `router`, `ip access-list`, `line`, `route-map`, `vlan`, `policy-map`, `class-map`, `crypto`, `aaa`, `ip vrf`, `vrf definition`, and more
- `!` separators and `end` marker handled
- Top-level commands collected in `_globals`

### JunOS
- Curly-brace delimited blocks
- Semicolon-terminated statements
- Nested hierarchy (system, interfaces, protocols, firewall, etc.)
- `inactive:` prefix support
- Block and line comments stripped

### Arista EOS
- IOS-like indentation (extends Cisco parser)
- EOS-specific sections: `management api`, `management ssh`, `vrf instance`, `daemon`, `monitor`, `interface Vxlan`, etc.
- MLAG, VXLAN, BGP EVPN awareness

## Architecture

```
src/netparse/
├── __init__.py          # Public API exports
├── parser.py            # ConfigParser — vendor detection + dispatch
├── diff.py              # ConfigDiff — structured diffing engine
├── serializers.py       # JSON/YAML serialize/deserialize helpers
├── cli.py               # Click CLI (parse, diff, detect commands)
└── vendors/
    ├── __init__.py
    ├── cisco.py         # CiscoIOSParser — indentation-based parsing
    ├── junos.py         # JunosParser — curly-brace tokenizer + recursive descent
    └── arista.py        # AristaParser — extends CiscoIOSParser with EOS patterns
```

**Design decisions:**
- Vendor detection uses heuristic scoring (pattern matching) — JunOS is most distinctive (curly braces), Arista checked before Cisco (more specific keywords)
- Cisco/Arista parsing: iterative indentation-level tracking with lookahead for sub-sections
- JunOS parsing: tokenize → recursive descent through `{`/`}` blocks
- Diff engine: recursive dict comparison with special list handling (set-based, order-independent)

## Development

```bash
git clone https://github.com/cwccie/netparse.git
cd netparse
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=netparse --cov-report=term-missing

# Lint
ruff check src/ tests/
```

## License

MIT License — Copyright (c) 2026 Corey Wade. See [LICENSE](LICENSE) for details.
