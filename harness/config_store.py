"""Persistent config store for enabled/disabled components."""

import json
import os
from pathlib import Path

from .registry import AGENT_DEFS, HOOK_DEFS, MCP_DEFS

CONFIG_DIR = Path(__file__).parent / "data"
CONFIG_FILE = CONFIG_DIR / "config.json"


def _default_config() -> dict:
    return {
        "hooks": {name: True for name in HOOK_DEFS},
        "agents": {name: True for name in AGENT_DEFS},
        "mcp": {name: True for name in MCP_DEFS},
    }


def load_config() -> dict:
    CONFIG_DIR.mkdir(exist_ok=True)
    if not CONFIG_FILE.exists():
        config = _default_config()
        CONFIG_FILE.write_text(json.dumps(config, indent=2))
        return config
    try:
        return json.loads(CONFIG_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        config = _default_config()
        CONFIG_FILE.write_text(json.dumps(config, indent=2))
        return config


def save_config(config: dict) -> None:
    CONFIG_DIR.mkdir(exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2))


def set_enabled(category: str, name: str, enabled: bool) -> dict:
    config = load_config()
    if category not in config:
        config[category] = {}
    config[category][name] = enabled
    save_config(config)
    return config
