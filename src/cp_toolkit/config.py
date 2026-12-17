"""Configuration management for cp-toolkit."""

import json
import os
from pathlib import Path

DEFAULT_CONFIG = {
    "handle": "",
    "language_id": 89,
    "standard": "gnu++17",
    "optimize": "2",
    "compiler": "g++",
    "timeout": 2.0,
    "port": 27121,
    "chrome_timeout": 8,
    "track_timeout": 120,
    "poll_interval": 2.2,
}


def get_config_dir():
    # type: () -> Path
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    return home / ".cp-toolkit"


def get_config_path():
    # type: () -> Path
    return get_config_dir() / "config.json"


def load_config():
    # type: () -> dict
    """Load user config, merged over defaults. Returns defaults on any error."""
    config = DEFAULT_CONFIG.copy()
    path = get_config_path()
    if not path.is_file():
        return config
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return config
    if not isinstance(data, dict):
        return config
    for key in DEFAULT_CONFIG:
        if key in data:
            config[key] = data[key]
    return config


def ensure_config_exists(example_path=None):
    # type: (Path | None) -> Path
    """Create config file from defaults/example if missing. Returns config path."""
    path = get_config_path()
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    if example_path is not None and example_path.is_file():
        path.write_text(example_path.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        path.write_text(json.dumps(DEFAULT_CONFIG, indent=2) + "\n", encoding="utf-8")
    return path


def resolve_handle(header_handle=None, cli_handle=None):
    # type: (str | None, str | None) -> str
    """Resolve Codeforces handle: CLI arg -> header -> user config."""
    if cli_handle:
        value = cli_handle.strip()
        if value:
            return value
    if header_handle:
        value = header_handle.strip()
        if value:
            return value
    cfg_handle = str(load_config().get("handle", "") or "").strip()
    if cfg_handle:
        return cfg_handle
    raise ValueError(
        "Codeforces handle not found. Add '- Codeforces: <handle>' to your .cpp header "
        "or set \"handle\" in ~/.cp-toolkit/config.json."
    )
