"""Keyword and place filters shared by collectors."""

from __future__ import annotations

from typing import Any


def _terms(config: dict[str, Any], key: str) -> list[str]:
    filters = config.get("filters") or {}
    values = filters.get(key) or []
    return [str(value).lower() for value in values if str(value).strip()]


def keep_text(text: str, config: dict[str, Any]) -> bool:
    blob = text.lower()
    keywords = _terms(config, "keywords")
    places = _terms(config, "places")
    if keywords and not any(keyword in blob for keyword in keywords):
        return False
    if places and not any(place in blob for place in places):
        return False
    return True


def accepted_country(country: str | None, config: dict[str, Any]) -> bool:
    if not country:
        return True
    allowed = config.get("filters", {}).get("countries") or []
    if not allowed:
        return True
    return country in allowed
