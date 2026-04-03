from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT_DIR / "config" / "workspace.json"
DEFAULT_DB_PATH = ROOT_DIR / "data" / "nt8-cua.sqlite"
DEFAULT_CAPTURES_DIR = ROOT_DIR / "data" / "captures"
DEFAULT_RUNS_DIR = ROOT_DIR / "data" / "runs"


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
