"""Read and write the JSON stores used by the CLI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from gulf_radar.models import Project


def dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_projects(path: Path, projects: list[Project]) -> None:
    dump_json(path, [project.to_dict() for project in projects])


def read_projects(path: Path) -> list[Project]:
    if not path.is_file():
        return []
    data = load_json(path)
    if not isinstance(data, list):
        raise ValueError(f"{path} must contain a list of projects")
    return [Project.from_dict(item) for item in data]
