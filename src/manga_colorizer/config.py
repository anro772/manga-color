from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping
import os


def parse_dotenv(dotenv_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    path = Path(dotenv_path)
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def resolve_api_key(
    env: Mapping[str, str] | None = None,
    dotenv_path: Path | str = ".env",
    prompt_func: Callable[[str], str] = input,
) -> str:
    env_values = dict(os.environ if env is None else env)
    api_key = env_values.get("GEMINI_API_KEY")
    if api_key:
        return api_key.strip()

    dotenv_values = parse_dotenv(Path(dotenv_path))
    api_key = dotenv_values.get("GEMINI_API_KEY")
    if api_key:
        return api_key.strip()

    return prompt_func("Enter GEMINI_API_KEY: ").strip()
