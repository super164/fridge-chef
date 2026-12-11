from pathlib import Path
from fridgechef.llm import make_model
from fridgechef.config import Config


def test_make_model_uses_config_values():
    cfg=Config(
        api_key="sk-test",
        base_url="https://api.deepseek.com",
        model="model-x",
        db_path=Path("data/fridgechef.db"),
        recipes_path=Path("data/recipes.json"),
    )
    model=make_model(cfg)
    assert model.model_name=="model-x"
