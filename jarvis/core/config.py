import os
import re
from pathlib import Path

import yaml
from dotenv import load_dotenv


_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _resolve_env_vars(value):
    if isinstance(value, str):
        pattern = re.compile(r"\$\{(\w+)\}")
        def replacer(match):
            return os.environ.get(match.group(1), "")
        return pattern.sub(replacer, value)
    if isinstance(value, dict):
        return {k: _resolve_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env_vars(v) for v in value]
    return value


class Config:
    _instance = None

    def __init__(self, config_path: str | None = None):
        load_dotenv(_PROJECT_ROOT / ".env")
        path = Path(config_path) if config_path else _PROJECT_ROOT / "config.yaml"
        with open(path, "r", encoding="utf-8") as f:
            self._data = _resolve_env_vars(yaml.safe_load(f))

    @classmethod
    def load(cls, config_path: str | None = None) -> "Config":
        if cls._instance is None:
            cls._instance = cls(config_path)
        return cls._instance

    def get(self, dotted_key: str, default=None):
        keys = dotted_key.split(".")
        val = self._data
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
                if val is None:
                    return default
            else:
                return default
        return val

    @property
    def project_root(self) -> Path:
        return _PROJECT_ROOT

    @property
    def data(self) -> dict:
        return self._data
