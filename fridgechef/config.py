from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
import os


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True)
class Config:
    api_key: str
    base_url: str
    model: str
    db_path: Path
    recipes_path: Path


class ConfigError(Exception):
    """配置缺失或非法。"""


def load_config(env: Mapping[str, str] | None = None) -> Config:
    env =os.environ if env is None else env

    api_key =(env.get("DEEPSEEK_API_KEY")or"").strip()
    if not api_key:
        raise ConfigError("缺少DEEPSEEK_API_KEY,请在.env中配置")
    model=(env.get("DEEPSEEK_MODEL")or"").strip()
    if not model:
        raise ConfigError("缺少DEEPSEEK_MODEL，请在.env中配置")

    base_url=(env.get("DEEPSEEK_BASE_URL","https://api.deepseek.com")).strip()
    db_path = _resolve_path(env.get("FRIDGECHEF_DB", "data/fridgechef.db"))
    recipes_path = _resolve_path(env.get("FRIDGECHEF_RECIPES", "data/recipes.json"))

    return Config(api_key, base_url, model, db_path, recipes_path)