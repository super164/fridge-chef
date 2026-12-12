from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver

from fridgechef.agent import build_agent
from fridgechef.config import Config


def test_build_agent_has_invoke():
    cfg = Config(
        api_key="sk-test",
        base_url="https://api.deepseek.com",
        model="model-x",
        db_path=Path("data/fridgechef.db"),
        recipes_path=Path("data/recipes.json"),
    )
    agent = build_agent(cfg, tools=[], checkpointer=InMemorySaver())
    assert hasattr(agent, "invoke")