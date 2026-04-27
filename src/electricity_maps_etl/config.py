import json
from pathlib import Path
from typing import Any, Dict


CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


def load_json_config(name: str) -> Dict[str, Any]:
    path = CONFIG_DIR / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    return json.loads(path.read_text())


def load_credentials() -> Dict[str, Any]:
    return load_json_config("credentials")
