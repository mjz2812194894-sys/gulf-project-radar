"""Pluggable collectors. Register a new class with `@register` and list its type in sources.yaml."""

from __future__ import annotations

from typing import Any

from gulf_radar.collectors.base import REGISTRY, Collector, register
from gulf_radar.collectors.rss import RssCollector
from gulf_radar.collectors.x_search import XSearchCollector

# Importing the modules registers the classes.
_ = (RssCollector, XSearchCollector)


def build_collectors(config: dict[str, Any]) -> list[Collector]:
    collectors: list[Collector] = []
    for block in config.get("collectors") or []:
        if not isinstance(block, dict):
            raise ValueError("Each collector entry must be a mapping")
        if not block.get("enabled", True):
            continue
        kind = str(block.get("type") or "")
        cls = REGISTRY.get(kind)
        if cls is None:
            known = ", ".join(sorted(REGISTRY)) or "(none)"
            raise ValueError(f"Unknown collector type {kind!r}. Registered types: {known}")
        collectors.append(cls(block, config))
    return collectors


__all__ = ["REGISTRY", "Collector", "build_collectors", "register"]
