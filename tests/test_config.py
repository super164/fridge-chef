import pytest

from fridgechef.config import ConfigError, PROJECT_ROOT, load_config

def test_load_config_reads_required_values():
    cfg = load_config({
        "DEEPSEEK_API_KEY": "sk-test",
        "DEEPSEEK_MODEL": "model-x",
    })
    assert cfg.api_key == "sk-test"
    assert cfg.model == "model-x"
    assert cfg.base_url == "https://api.deepseek.com"
    assert cfg.db_path == PROJECT_ROOT / "data/fridgechef.db"
    assert cfg.recipes_path == PROJECT_ROOT / "data/recipes.json"

def test_missing_api_key_raises_clear_error():
    with pytest.raises(ConfigError, match="DEEPSEEK_API_KEY"):
        load_config({"DEEPSEEK_MODEL": "model-x"})

def test_blank_api_key_raises_clear_error():
    with pytest.raises(ConfigError, match="DEEPSEEK_API_KEY"):
        load_config({"DEEPSEEK_API_KEY": "   ", "DEEPSEEK_MODEL": "model-x"})
