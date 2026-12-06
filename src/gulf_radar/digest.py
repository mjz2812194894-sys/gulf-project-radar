"""Weekly Markdown digest of new and changed projects."""

from __future__ import annotations

from datetime import date

from gulf_radar.models import Project, steel_label

_COMPARE_FIELDS = (
    "stage",
    "progress_note",
    "investment_value",
    "package",
    "package_awardee",
    "epc_contractor",
    "owner_developer",
    "steel_tonnage_tonnes",
    "city",
    "industrial_zone",
)


def _cell(value: str | None) -> str:
    if not value:
        return "—"
    return value.replace("|", "\\|").replace("\n", " ")


def _field_label(project: Project, field: str) -> str:
    value = getattr(project, field)
    if field == "steel_tonnage_tonnes":
        return steel_label(value)
    if value is None or value == "":
        return "—"
    return str(value)


def changes_between(previous: Project, current: Project) -> list[tuple[str, str, str]]:
    found: list[tuple[str, str, str]] = []
    for field in _COMPARE_FIELDS:
        old = _field_label(previous, field)
        new = _field_label(current, field)
        if old != new:
            found.append((field.replace("_", " "), old, new))
    return found


def render_digest(
    current: list[Project],
    previous: list[Project],
    *,
    on: date | None = None,
    demo: bool = False,
    baseline_label: str = "the previous snapshot",
) -> str:
    today = on or date.today()
    previous_by_id = {project.id: project for project in previous}
    current_ids = {project.id for project in current}
    new_projects = [project for project in current if project.id not in previous_by_id]
    changed: list[tuple[Project, list[tuple[str, str, str]]]] = []
    for project in current:
        prior = previous_by_id.get(project.id)
        if prior is None:
            continue
        delta = changes_between(prior, project)
        if delta:
            changed.append((project, delta))
    removed = [project for project in previous if project.id not in current_ids]

    mode = "Demo mode replays the bundled public-report snapshot and does not call the Grok API." if demo else "Live mode. Records were extracted with the Grok API."
    lines = [
        f"# Gulf Project Radar — week ending {today.isoformat()}",
        "",
        mode,
        "",
        "Steel tonnage is **Undisclosed** unless a source stated a steel weight. Floor area and production capacity are never converted into tonnes.",
        "",
        f"Compared with {baseline_label}: {len(new_projects)} new, {len(changed)} changed, {len(removed)} no longer in the store, {len(current)} tracked.",
        "",
        "## New projects",
        "",
    ]
    lines.extend(_table(new_projects) if new_projects else ["No new projects in this snapshot.", ""])
    lines.extend(["## Changed projects", ""])
    if not changed:
        lines.extend(["No field changes since the previous snapshot.", ""])
    else:
        for project, delta in changed:
            lines.append(f"### {project.project_name}")
            lines.append("")
            lines.append(f"Source: {project.source_url}")
            lines.append("")
            for field, old, new in delta:
                lines.append(f"- {field}: {old} → {new}")
            lines.append("")
    if removed:
        lines.extend(["## Dropped from the store", ""])
        for project in removed:
            lines.append(f"- {project.project_name}")
        lines.append("")
    lines.extend(["## All tracked projects", ""])
    lines.extend(_table(sorted(current, key=lambda project: project.source_date or "", reverse=True)))
    lines.append("Sample and live records keep a null steel tonnage when the source does not state one. The dashboard prints that null as Undisclosed.")
    lines.append("")
    return "\n".join(lines)


def _table(projects: list[Project]) -> list[str]:
    header = [
        "| Project | Country | Stage | Sector | Investment | Steel | Source date |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    rows = []
    for project in projects:
        rows.append(
            "| "
            + " | ".join(
                [
                    _cell(project.project_name),
                    _cell(project.country),
                    _cell(project.stage),
                    _cell(project.sector),
                    _cell(project.investment_value),
                    steel_label(project.steel_tonnage_tonnes),
                    _cell(project.source_date),
                ]
            )
            + " |"
        )
    return header + rows + [""]
