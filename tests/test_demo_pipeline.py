import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from gulf_radar.models import steel_label
from gulf_radar.pipeline import run_pipeline
from gulf_radar.store import read_projects

ROOT = Path(__file__).resolve().parents[1]


def _stage(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / "config", tmp_path / "config")
    shutil.copytree(ROOT / "data" / "sample", tmp_path / "data" / "sample")
    (tmp_path / "pyproject.toml").write_text("name = 'test'\n", encoding="utf-8")
    return tmp_path


def test_sample_records_and_demo_pipeline(tmp_path):
    root = _stage(tmp_path)
    raw = json.loads((root / "data" / "sample" / "raw_items.json").read_text(encoding="utf-8"))
    assert 15 <= len(raw) <= 30
    for item in raw:
        assert item["url"].startswith("https://")
        assert item["demo_extraction"]["project_name"]
        assert item["demo_extraction"]["steel_tonnage_tonnes"] is None

    env = os.environ.copy()
    env.pop("XAI_API_KEY", None)
    env["RADAR_ROOT"] = str(root)
    completed = subprocess.run(
        [sys.executable, "-m", "gulf_radar", "pipeline", "--demo", "--date", "2026-12-06"],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Demo" in completed.stdout

    projects = read_projects(root / "data" / "projects.json")
    assert 15 <= len(projects) <= 25
    names = {project.project_name for project in projects}
    assert "Amiral petrochemical complex" in names
    assert "Duqm Refinery" in names
    assert "Bahri Bonded Zone" in names
    assert len(names) == len(projects)
    for project in projects:
        assert project.steel_tonnage_tonnes is None
        assert steel_label(project.steel_tonnage_tonnes) == "Undisclosed"
        assert project.source_url.startswith("https://")

    amiral = next(project for project in projects if "Amiral" in project.project_name)
    assert len(amiral.sources) == 2

    html = (root / "docs" / "index.html").read_text(encoding="utf-8")
    assert "Gulf Project Radar" in html
    assert "Undisclosed" in html
    assert "Amiral petrochemical complex" in html
    assert "Demo snapshot" in html

    digest = (root / "digests" / "weekly-2026-12-06.md").read_text(encoding="utf-8")
    assert "New projects" in digest
    assert "Undisclosed" in digest
    assert "Amiral" in digest


def test_library_pipeline_matches_cli(tmp_path):
    root = _stage(tmp_path)
    result = run_pipeline(root, demo=True, on=__import__("datetime").date(2026, 12, 6))
    assert result["projects"] >= 15
    assert Path(result["site"]).is_file()
