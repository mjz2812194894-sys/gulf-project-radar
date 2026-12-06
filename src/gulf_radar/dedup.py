"""Decide when two records describe the same project, and merge updates."""

from __future__ import annotations

import re

from gulf_radar.models import Project, SourceRef

_STOP = {
    "a",
    "an",
    "and",
    "at",
    "co",
    "company",
    "complex",
    "development",
    "expansion",
    "facilities",
    "facility",
    "factory",
    "for",
    "in",
    "industrial",
    "its",
    "limited",
    "ltd",
    "new",
    "of",
    "plant",
    "project",
    "the",
}

# Shared industry words are not enough to call two projects the same.
_COMMON_ANCHORS = {
    "chemical",
    "chemicals",
    "energy",
    "gas",
    "global",
    "green",
    "hydrogen",
    "industrial",
    "international",
    "national",
    "oil",
    "power",
    "saudi",
    "steel",
}

_PHASE_WORD = {
    "1": "1",
    "2": "2",
    "3": "3",
    "4": "4",
    "i": "1",
    "ii": "2",
    "iii": "3",
    "iv": "4",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
}


def _phase_token(match: re.Match[str]) -> str:
    return "phase" + _PHASE_WORD.get(match.group(1).lower(), match.group(1).lower())


def tokens(name: str) -> list[str]:
    text = name.lower().replace("&", " and ")
    text = re.sub(
        r"\bphase[\s-]*(one|two|three|four|i{1,3}|[0-9]+)\b",
        _phase_token,
        text,
    )
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return [part for part in text.split() if part not in _STOP]


def phases_of(name: str) -> set[str]:
    return {token for token in tokens(name) if token.startswith("phase") and token != "phase"}


def anchors_of(name: str) -> set[str]:
    found: set[str] = set()
    for token in tokens(name):
        if token.startswith("phase"):
            continue
        if len(token) < 4 or token in _COMMON_ANCHORS:
            continue
        found.add(token)
    return found


def same_project(left: Project, right: Project) -> bool:
    if left.country and right.country and left.country != right.country:
        return False
    left_phases = phases_of(left.project_name)
    right_phases = phases_of(right.project_name)
    if left_phases and right_phases and left_phases != right_phases:
        return False

    left_anchors = anchors_of(left.project_name)
    right_anchors = anchors_of(right.project_name)
    if left_anchors and right_anchors:
        if left_anchors <= right_anchors or right_anchors <= left_anchors:
            return True

    left_tokens = set(tokens(left.project_name))
    right_tokens = set(tokens(right.project_name))
    if left_tokens and left_tokens == right_tokens:
        return True
    if not left_tokens or not right_tokens:
        return False
    overlap = left_tokens & right_tokens
    if not overlap:
        return False
    shorter = left_tokens if len(left_tokens) <= len(right_tokens) else right_tokens
    contain = len(overlap) / len(shorter)
    union = left_tokens | right_tokens
    jaccard = len(overlap) / len(union)
    distinctive = [
        token
        for token in overlap
        if len(token) >= 5 and not token.startswith("phase") and token not in _COMMON_ANCHORS
    ]
    if contain >= 0.8 and distinctive:
        return True
    if jaccard >= 0.6 and distinctive:
        return True
    return False


def _prefer_newer(current: str | None, incoming: str | None, incoming_is_newer: bool) -> str | None:
    if incoming_is_newer and incoming:
        return incoming
    if current:
        return current
    return incoming


def _date_key(value: str | None) -> str:
    return value or ""


def merge_projects(existing: Project, incoming: Project) -> Project:
    incoming_is_newer = _date_key(incoming.source_date) > _date_key(existing.source_date)
    if len(incoming.project_name) > len(existing.project_name):
        base_name = incoming.project_name
    else:
        base_name = existing.project_name

    steel = existing.steel_tonnage_tonnes
    conflict = existing.tonnage_conflict
    note_parts: list[str] = []
    for piece in (existing.notes, incoming.notes):
        if piece and piece not in note_parts:
            note_parts.append(piece)
    notes = " ".join(note_parts) if note_parts else None
    other_steel = incoming.steel_tonnage_tonnes
    if steel is None:
        steel = other_steel
    elif other_steel is not None and abs(steel - other_steel) > 0.1:
        conflict = True
        kept = other_steel if incoming_is_newer else steel
        prior = steel if incoming_is_newer else other_steel
        steel = kept
        extra = (
            f"Steel tonnage conflict: {prior:g} t and {kept:g} t were both stated. "
            f"The figure from the later source is kept. Neither figure was inferred."
        )
        notes = f"{notes} {extra}".strip() if notes else extra

    sources: list[SourceRef] = []
    seen: set[str] = set()
    for source in [*existing.sources, *incoming.sources]:
        if source.url and source.url not in seen:
            seen.add(source.url)
            sources.append(source)

    dates = [value for value in (existing.first_seen, incoming.first_seen, existing.source_date, incoming.source_date) if value]
    first_seen = min(dates) if dates else None
    last_candidates = [value for value in (existing.last_seen, incoming.last_seen, existing.source_date, incoming.source_date) if value]
    last_seen = max(last_candidates) if last_candidates else None

    newer = incoming if incoming_is_newer else existing
    older = existing if incoming_is_newer else incoming

    def pick(attr: str) -> str | None:
        return _prefer_newer(getattr(older, attr), getattr(newer, attr), True)

    source_url = newer.source_url or older.source_url
    return Project(
        id=existing.id or incoming.id,
        project_name=base_name,
        country=pick("country"),
        city=pick("city"),
        industrial_zone=pick("industrial_zone"),
        owner_developer=pick("owner_developer"),
        epc_contractor=pick("epc_contractor"),
        package=pick("package"),
        package_awardee=pick("package_awardee"),
        stage=pick("stage"),
        steel_tonnage_tonnes=steel,
        investment_value=pick("investment_value"),
        investment_usd=newer.investment_usd if newer.investment_usd is not None else older.investment_usd,
        sector=pick("sector"),
        summary=pick("summary"),
        source_url=source_url,
        source_date=newer.source_date or older.source_date,
        sources=sources,
        first_seen=first_seen,
        last_seen=last_seen,
        progress_note=pick("progress_note"),
        notes=notes,
        tonnage_conflict=conflict,
    )


def deduplicate(projects: list[Project]) -> list[Project]:
    """Merge records that refer to the same project. Input order is preserved for new ids."""
    merged: list[Project] = []
    for project in projects:
        for index, existing in enumerate(merged):
            if same_project(existing, project):
                merged[index] = merge_projects(existing, project)
                break
        else:
            merged.append(project)
    return merged
