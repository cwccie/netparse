"""netparse — Multi-vendor network device configuration parser.

Parse Cisco IOS, JunOS, and Arista EOS configurations into structured
Python dicts, with JSON/YAML serialization and diff support.

Quick start::

    from netparse import ConfigParser, ConfigDiff, to_json, to_yaml

    parser = ConfigParser()
    config = parser.parse(open("router.cfg").read())
    print(to_json(config))

    # Diff two configs
    differ = ConfigDiff()
    changes = differ.diff(old_config, new_config)
"""

from netparse.diff import ConfigDiff
from netparse.parser import ConfigParser, Vendor
from netparse.serializers import from_json, from_yaml, to_json, to_yaml

__version__ = "0.1.0"

__all__ = [
    "ConfigParser",
    "ConfigDiff",
    "Vendor",
    "to_json",
    "to_yaml",
    "from_json",
    "from_yaml",
    "__version__",
]
