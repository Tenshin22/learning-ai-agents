import json
from pathlib import Path
from typing import Any, TypedDict

SETTINGS_FILE = Path(__file__).with_name("settings.json")


class Settings(TypedDict):
    model: str
    temperature: float
    max_tokens: int
    system_prompt: str
    max_steps: int


# Значения по умолчанию, если файла нет или в нём не хватает какого-то ключа.
DEFAULTS: Settings = {
    "model": "qwen3.6-35b-a3b",
    "temperature": 1.0,
    "max_tokens": 2000,
    "system_prompt": "Ты помощник.",
    "max_steps": 5,
}


def load_settings() -> Settings:
    data: dict[str, Any] = {}
    if SETTINGS_FILE.exists():
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))

    return {
        "model": data.get("model", DEFAULTS["model"]),
        "temperature": data.get("temperature", DEFAULTS["temperature"]),
        "max_tokens": data.get("max_tokens", DEFAULTS["max_tokens"]),
        "system_prompt": data.get("system_prompt", DEFAULTS["system_prompt"]),
        "max_steps": data.get("max_steps", DEFAULTS["max_steps"]),
    }
