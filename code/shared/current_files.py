"""Which version of a file is the current one? Answer: config/current_files.json.
Scripts call current("ai_outputs") or current("worksheet") instead of naming a dated file."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "current_files.json"


def current(key):
    """Path (relative to the repo) of the current version; stops if it does not exist."""
    path = json.loads(CONFIG.read_text(encoding="utf-8"))[key]
    if not (ROOT / path).exists():
        raise SystemExit(f"config/current_files.json: '{key}' points to {path}, which does not exist")
    return path
