"""CLI operations: collect, extract, digest, and build the static site."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from gulf_radar.collectors import build_collectors
from gulf_radar.collectors.base import RawItem
from gulf_radar.config import load_config
from gulf_radar.dedup import deduplicate
from gulf_radar.digest import render_digest
from gulf_radar.extract import extraction_to_project, parse_json_object
from gulf_radar.filtering import accepted_country
from gulf_radar.models import validation_error
from gulf_radar.store import dump_json, load_json, read_projects, write_projects


def raw_path(root: Path) -> Path:
    return root / "data" / "raw" / "items.json"


def projects_path(root: Path) -> Path:
    return root / "data" / "projects.json"


def sample_raw_path(root: Path) -> Path:
    return root / "data" / "sample" / "raw_items.json"


def baseline_path(root: Path) -> Path:
    return root / "data" / "sample" / "previous_snapshot.json"


def previous_path(root: Path) -> Path:
    return root / "data" / "previous" / "projects.json"


def collect(root: Path, *, demo: bool) -> list[RawItem]:
    if demo:
        path = sample_raw_path(root)
        if not path.is_file():
            raise FileNotFoundError(f"Bundled sample is missing: {path}")
        items = [RawItem.from_dict(row) for row in load_json(path)]
        dump_json(raw_path(root), [item.to_dict() for item in items])
        print(f"Demo collect: {len(items)} bundled items -> {raw_path(root).relative_to(root)}")
        return items

    config = load_config(root)
    items: list[RawItem] = []
    for collector in build_collectors(config):
        if collector.requires_api and not _api_key():
            print(f"Skipping {collector.name}: XAI_API_KEY is not set.")
            continue
        print(f"Collecting with {collector.name}...")
        found = collector.collect()
        print(f"  {len(found)} item(s)")
        items.extend(found)
    dump_json(raw_path(root), [item.to_dict() for item in items])
    print(f"Wrote {len(items)} raw items -> {raw_path(root).relative_to(root)}")
    return items


def extract(root: Path, *, demo: bool) -> list:
    path = raw_path(root)
    if not path.is_file():
        raise FileNotFoundError("No raw items. Run `radar collect` first.")
    items = [RawItem.from_dict(row) for row in load_json(path)]
    config = load_config(root)
    client = None if demo else _live_client()
    projects = []
    skipped = 0
    for item in items:
        if not item.url.startswith(("http://", "https://")):
            print(f"Skipping {item.id}: no source URL")
            skipped += 1
            continue
        if demo:
            if not item.demo_extraction:
                print(f"Skipping {item.id}: demo item has no reference extraction")
                skipped += 1
                continue
            payload = item.demo_extraction
        else:
            from gulf_radar.grok import extract_payload

            assert client is not None
            payload = parse_json_object(extract_payload(client, item.title, item.text, item.url))
        try:
            project = extraction_to_project(item, payload)
        except ValueError as exc:
            print(f"Skipping {item.id}: {exc}")
            skipped += 1
            continue
        if not accepted_country(project.country, config):
            print(f"Skipping {project.project_name}: country {project.country} is outside the configured list")
            skipped += 1
            continue
        projects.append(project)
    merged = deduplicate(projects)
    for project in merged:
        validation_error(project)
    write_projects(projects_path(root), merged)
    mode = "Demo extract" if demo else "Grok extract"
    print(f"{mode}: {len(items) - skipped} records -> {len(merged)} projects after dedup ({skipped} skipped)")
    print(f"Wrote {projects_path(root).relative_to(root)}")
    return merged


def load_baseline(root: Path, *, demo: bool) -> tuple[list, str]:
    previous = previous_path(root)
    if previous.is_file():
        return read_projects(previous), "the previous local snapshot"
    bundled = baseline_path(root)
    if demo and bundled.is_file():
        return read_projects(bundled), "the bundled sample baseline (an earlier slice of this snapshot)"
    return [], "an empty baseline"


def digest(root: Path, *, demo: bool, on: date | None = None) -> Path:
    projects = read_projects(projects_path(root))
    if not projects:
        raise FileNotFoundError("No projects to digest. Run `radar extract` first.")
    previous, label = load_baseline(root, demo=demo)
    text = render_digest(projects, previous, on=on, demo=demo, baseline_label=label)
    day = on or date.today()
    path = root / "digests" / f"weekly-{day.isoformat()}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    # The next run compares against this result. The bundled baseline stays put.
    write_projects(previous_path(root), projects)
    print(f"Wrote {path.relative_to(root)}")
    return path


def build_site(root: Path, *, demo: bool) -> Path:
    from gulf_radar.site import render_site

    projects = read_projects(projects_path(root))
    if not projects:
        raise FileNotFoundError("No projects to publish. Run `radar extract` first.")
    html = render_site(projects, demo=demo)
    path = root / "docs" / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    print(f"Wrote {path.relative_to(root)}")
    return path


def run_pipeline(root: Path, *, demo: bool, on: date | None = None) -> dict[str, Any]:
    items = collect(root, demo=demo)
    projects = extract(root, demo=demo)
    digest_path = digest(root, demo=demo, on=on)
    site_path = build_site(root, demo=demo)
    return {
        "items": len(items),
        "projects": len(projects),
        "digest": str(digest_path),
        "site": str(site_path),
    }


def _api_key() -> str:
    import os

    return os.getenv("XAI_API_KEY") or ""


def _live_client() -> Any:
    from gulf_radar.grok import make_client

    return make_client()
