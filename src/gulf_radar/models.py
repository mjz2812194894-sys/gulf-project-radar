"""Project records and the JSON schema sent to the Grok API."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

STAGES = (
    "announced",
    "land agreement",
    "design",
    "tender",
    "awarded",
    "under construction",
    "operating",
)

PACKAGES = ("EPC", "steel structure", "equipment", "construction")

COUNTRY_ALIASES = {
    "ksa": "Saudi Arabia",
    "kingdom of saudi arabia": "Saudi Arabia",
    "saudi": "Saudi Arabia",
    "saudi arabia": "Saudi Arabia",
    "sultanate of oman": "Oman",
    "oman": "Oman",
}

_STAGE_ALIASES = {
    "under_construction": "under construction",
    "under-construction": "under construction",
    "land_agreement": "land agreement",
    "land-agreement": "land agreement",
    "in construction": "under construction",
    "construction": "under construction",
    "operational": "operating",
    "in operation": "operating",
}

EXTRACTION_FIELDS = (
    "project_name",
    "country",
    "city",
    "industrial_zone",
    "owner_developer",
    "epc_contractor",
    "package",
    "package_awardee",
    "stage",
    "steel_tonnage_tonnes",
    "investment_value",
    "investment_usd",
    "sector",
    "summary",
    "progress_note",
    "notes",
)


def _nullable_string() -> dict[str, Any]:
    return {"type": ["string", "null"]}


def extraction_schema() -> dict[str, Any]:
    """JSON schema for Grok structured output. Every key is required and nullable where noted."""
    properties: dict[str, Any] = {
        "project_name": {"type": "string"},
        "country": _nullable_string(),
        "city": _nullable_string(),
        "industrial_zone": _nullable_string(),
        "owner_developer": _nullable_string(),
        "epc_contractor": _nullable_string(),
        "package": {"type": ["string", "null"], "enum": [*PACKAGES, None]},
        "package_awardee": _nullable_string(),
        "stage": {"type": ["string", "null"], "enum": [*STAGES, None]},
        "steel_tonnage_tonnes": {"type": ["number", "null"]},
        "investment_value": _nullable_string(),
        "investment_usd": {"type": ["integer", "null"]},
        "sector": _nullable_string(),
        "summary": _nullable_string(),
        "progress_note": _nullable_string(),
        "notes": _nullable_string(),
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(EXTRACTION_FIELDS),
        "properties": properties,
    }


@dataclass
class SourceRef:
    url: str
    title: str | None = None
    published: str | None = None
    source_name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SourceRef:
        return cls(
            url=str(data.get("url") or ""),
            title=_clean_str(data.get("title")),
            published=_clean_str(data.get("published")),
            source_name=_clean_str(data.get("source_name")),
        )


@dataclass
class Project:
    id: str
    project_name: str
    country: str | None
    city: str | None
    industrial_zone: str | None
    owner_developer: str | None
    epc_contractor: str | None
    package: str | None
    package_awardee: str | None
    stage: str | None
    steel_tonnage_tonnes: float | None
    investment_value: str | None
    investment_usd: int | None
    sector: str | None
    summary: str | None
    source_url: str
    source_date: str | None
    sources: list[SourceRef] = field(default_factory=list)
    first_seen: str | None = None
    last_seen: str | None = None
    progress_note: str | None = None
    notes: str | None = None
    tonnage_conflict: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["sources"] = [s.to_dict() if isinstance(s, SourceRef) else s for s in self.sources]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        sources = [SourceRef.from_dict(s) for s in data.get("sources") or []]
        return cls(
            id=str(data.get("id") or ""),
            project_name=str(data.get("project_name") or ""),
            country=normalize_country(data.get("country")),
            city=_clean_str(data.get("city")),
            industrial_zone=_clean_str(data.get("industrial_zone")),
            owner_developer=_clean_str(data.get("owner_developer")),
            epc_contractor=_clean_str(data.get("epc_contractor")),
            package=normalize_package(data.get("package")),
            package_awardee=_clean_str(data.get("package_awardee")),
            stage=normalize_stage(data.get("stage")),
            steel_tonnage_tonnes=coerce_tonnage(data.get("steel_tonnage_tonnes")),
            investment_value=_clean_str(data.get("investment_value")),
            investment_usd=coerce_usd(data.get("investment_usd")),
            sector=_clean_str(data.get("sector")),
            summary=_clean_str(data.get("summary")),
            source_url=str(data.get("source_url") or ""),
            source_date=_clean_str(data.get("source_date")),
            sources=sources,
            first_seen=_clean_str(data.get("first_seen")),
            last_seen=_clean_str(data.get("last_seen")),
            progress_note=_clean_str(data.get("progress_note")),
            notes=_clean_str(data.get("notes")),
            tonnage_conflict=bool(data.get("tonnage_conflict")),
        )


def steel_label(tonnes: float | None) -> str:
    if tonnes is None:
        return "Undisclosed"
    if tonnes >= 100:
        return f"{tonnes:,.0f} t"
    return f"{tonnes:g} t"


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"null", "none", "n/a", "na", "undisclosed", "unknown", "-"}:
        return None
    return text


def normalize_country(value: Any) -> str | None:
    text = _clean_str(value)
    if text is None:
        return None
    return COUNTRY_ALIASES.get(text.lower(), text)


def normalize_stage(value: Any) -> str | None:
    text = _clean_str(value)
    if text is None:
        return None
    key = text.lower().replace("_", " ")
    key = _STAGE_ALIASES.get(key, key)
    return key


def normalize_package(value: Any) -> str | None:
    text = _clean_str(value)
    if text is None:
        return None
    lookup = {p.lower(): p for p in PACKAGES}
    return lookup.get(text.lower(), text)


def coerce_tonnage(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if number < 0:
            return None
        return number
    text = _clean_str(value)
    if text is None:
        return None
    # Only a pure numeric string counts. Prose such as "about 5,000 tonnes"
    # is rejected so a label cannot smuggle in an inferred figure.
    compact = text.replace(",", "").replace(" ", "")
    if re.fullmatch(r"\d+(?:\.\d+)?", compact):
        return float(compact)
    return None


def coerce_usd(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        if value < 0:
            return None
        return int(round(value))
    text = _clean_str(value)
    if text is None:
        return None
    compact = text.replace(",", "").replace(" ", "").replace("$", "")
    if re.fullmatch(r"\d+", compact):
        return int(compact)
    return None


def validate_project(project: Project) -> list[str]:
    errors: list[str] = []
    if not project.project_name.strip():
        errors.append("project_name is required")
    if not project.source_url.startswith(("http://", "https://")):
        errors.append("source_url must be an http(s) URL")
    if project.stage is not None and project.stage not in STAGES:
        errors.append(f"stage must be one of {', '.join(STAGES)}")
    if project.package is not None and project.package not in PACKAGES:
        errors.append(f"package must be one of {', '.join(PACKAGES)}")
    if project.steel_tonnage_tonnes is not None and project.steel_tonnage_tonnes < 0:
        errors.append("steel_tonnage_tonnes cannot be negative")
    if project.investment_usd is not None and project.investment_usd < 0:
        errors.append("investment_usd cannot be negative")
    if project.source_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", project.source_date):
        errors.append("source_date must be YYYY-MM-DD")
    return errors


def validation_error(project: Project) -> None:
    errors = validate_project(project)
    if errors:
        raise ValueError(f"{project.project_name or '(unnamed)'}: " + "; ".join(errors))
