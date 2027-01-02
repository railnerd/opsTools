"""Shared PyYAML helpers preferring libyaml's C-accelerated CSafeLoader / CSafeDumper."""

from __future__ import annotations

from typing import Any

import yaml

_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_YAML_DUMPER = getattr(yaml, "CSafeDumper", yaml.SafeDumper)


def yaml_load(stream: Any) -> Any:
    """Parse YAML using CSafeLoader when available, falling back to SafeLoader."""
    return yaml.load(stream, Loader=_YAML_LOADER)


def yaml_dump(data: Any, stream: Any = None, **kwargs: Any) -> Any:
    """Serialize YAML using CSafeDumper when available, defaulting to sort_keys=False."""
    kwargs.setdefault("sort_keys", False)
    return yaml.dump(data, stream=stream, Dumper=_YAML_DUMPER, **kwargs)
