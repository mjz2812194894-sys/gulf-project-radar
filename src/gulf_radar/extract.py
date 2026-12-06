"""Turn a raw item into a project record, with or without the Grok API."""

from __future__ import annotations

import json
import re
from typing import Any

from gulf_radar.collectors.base import RawItem
from gulf_radar.dedup import tokens
from gulf_radar.filtering import accepted_country
from gulf_radar.models import (
    EXTRACTION_FIELDS,
    Project,
    SourceRef,
    normalize_country,
    normalize_package,
    normalize_stage,
    validation_error,
)

_STEEL_MENTION = re.compile(
    r"(steel.{0,80}\b(tonnes?|tons?|metric tons?)\b|"
    r"\b(tonnes?|tons?|metric tons?)\b.{0,80}steel)",
    re.IGNORECASE,
)
_USD_MENTION = re.compile(r"(\bUSD\b|US\$|\$)")


def parse_json_object(payload: str) -> dict[str, Any]:
    raw = payload.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?", "", raw, count=1, flags=re.IGNORECASE).strip()
        raw = re.sub(r"```$", "", raw).strip()
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Extraction must be a JSON object")
    return data


def project_id(name: str, country: str | None) -> str:
    country_bit = (country or "unspecified").lower().replace(" ", "-")
    body = "-".join(tokens(name)[:8]) or "project"
    slug = f"{country_bit}-{body}"
    slug = re.sub(r"[^a-z0-9-]+", "", slug)
    return slug[:90].strip("-")


def apply_evidence_guards(text: str, data: dict[str, Any]) -> dict[str, Any]:
    """Drop figures the source text does not actually state."""
    cleaned = dict(data)
    notes: list[str] = []
    existing = cleaned.get("notes")
    if isinstance(existing, str) and existing.strip():
        notes.append(existing.strip())

    tonnes = cleaned.get("steel_tonnage_tonnes")
    if isinstance(tonnes, (int, float)) and not isinstance(tonnes, bool):
        if not _STEEL_MENTION.search(text):
            cleaned["steel_tonnage_tonnes"] = None
            notes.append(
                "A steel tonnage was returned without a steel-weight statement in the source text, so it was discarded."
            )

    usd = cleaned.get("investment_usd")
    if isinstance(usd, (int, float)) and not isinstance(usd, bool):
        if not _USD_MENTION.search(text):
            cleaned["investment_usd"] = None
            notes.append(
                "A US-dollar amount was returned but the source text does not state a USD figure, so investment_usd was left empty."
            )

    cleaned["notes"] = " ".join(notes) if notes else None
    return cleaned


def extraction_to_project(item: RawItem, data: dict[str, Any]) -> Project:
    guarded = apply_evidence_guards(f"{item.title}\n{item.text}", data)
    country = normalize_country(guarded.get("country"))
    name = str(guarded.get("project_name") or "").strip()
    if not name:
        raise ValueError(f"{item.id}: extraction has no project_name")
    published = item.published
    project = Project(
        id=project_id(name, country),
        project_name=name,
        country=country,
        city=_optional(guarded.get("city")),
        industrial_zone=_optional(guarded.get("industrial_zone")),
        owner_developer=_optional(guarded.get("owner_developer")),
        epc_contractor=_optional(guarded.get("epc_contractor")),
        package=normalize_package(guarded.get("package")),
        package_awardee=_optional(guarded.get("package_awardee")),
        stage=normalize_stage(guarded.get("stage")),
        steel_tonnage_tonnes=_optional_number(guarded.get("steel_tonnage_tonnes")),
        investment_value=_optional(guarded.get("investment_value")),
        investment_usd=_optional_int(guarded.get("investment_usd")),
        sector=_optional(guarded.get("sector")),
        summary=_optional(guarded.get("summary")),
        source_url=item.url,
        source_date=published,
        sources=[
            SourceRef(
                url=item.url,
                title=item.title,
                published=published,
                source_name=item.source_name,
            )
        ],
        first_seen=published,
        last_seen=published,
        progress_note=_optional(guarded.get("progress_note")),
        notes=_optional(guarded.get("notes")),
    )
    # The collector URL is the record's source. A model-supplied URL is not used.
    validation_error(project)
    return project


def _optional(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if float(value) >= 0 else None
    return None


def _optional_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(round(float(value))) if float(value) >= 0 else None
    return None


def blank_extraction() -> dict[str, Any]:
    return {field: None for field in EXTRACTION_FIELDS}
