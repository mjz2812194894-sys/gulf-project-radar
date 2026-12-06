"""Load sources.yaml and resolve the project root."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    pass


def find_root(start: Path | None = None) -> Path:
    env = os.environ.get("RADAR_ROOT")
    if env:
        return Path(env).resolve()
    cursor = (start or Path.cwd()).resolve()
    for candidate in [cursor, *cursor.parents]:
        if (candidate / "config" / "sources.yaml").is_file() and (candidate / "pyproject.toml").is_file():
            return candidate
    return cursor


def load_config(root: Path) -> dict[str, Any]:
    path = root / "config" / "sources.yaml"
    if not path.is_file():
        raise ConfigError(f"Missing {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ConfigError("sources.yaml must be a mapping")
    return data


def load_dotenv(root: Path) -> None:
    env_path = root / ".env"
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv as _load
    except ImportError:
        return
    _load(env_path, override=False)
