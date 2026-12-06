"""Render the static dashboard as one HTML file."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from gulf_radar.models import STAGES, Project

_TEMPLATE = Path(__file__).resolve().parent / "templates" / "dashboard.html"


def render_site(projects: list[Project], *, demo: bool, generated: str | None = None) -> str:
    if not _TEMPLATE.is_file():
        raise FileNotFoundError(f"Dashboard template is missing: {_TEMPLATE}")
    template = _TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps([project.to_dict() for project in projects], ensure_ascii=False)
    payload = payload.replace("<", "\\u003c")
    meta = json.dumps(
        {
            "demo": demo,
            "generated": generated or date.today().isoformat(),
            "count": len(projects),
            "stages": list(STAGES),
        },
        ensure_ascii=False,
    )
    html = template.replace("/*__DATA__*/ null", payload).replace("/*__META__*/ null", meta)
    if "/*__DATA__*/" in html or "/*__META__*/" in html:
        raise RuntimeError("Dashboard template placeholders were not replaced")
    return html
