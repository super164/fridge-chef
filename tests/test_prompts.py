from langchain_core.language_models.fake_chat_models import FakeListChatModel

from fridgechef.prompts import SYSTEM_PROMPT, build_chain


def test_system_prompt_has_hard_rules():
    assert "FridgeChef" in SYSTEM_PROMPT
    assert "缺" in SYSTEM_PROMPT
    assert "不要编造" in SYSTEM_PROMPT


def test_build_chain_returns_model_text():
    model = FakeListChatModel(responses=["今晚可以做西红柿炒鸡蛋"])
    assert build_chain(model).invoke({"question": "吃什么"}) == "今晚可以做西红柿炒鸡蛋"