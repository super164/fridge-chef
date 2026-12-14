"""与 FridgeChef 无关的最小工具调用示例：天气助手。

照着这个结构改：
- weather_for  = 纯逻辑（对应 match_recipes）
- get_weather  = 工具包装（对应 find_recipes）
- build_agent  = 把工具接给模型
"""

import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

WEATHER = {
    "北京": "晴，25℃",
    "上海": "小雨，22℃",
    "广州": "多云，28℃",
}


def weather_for(city: str) -> str:
    """纯函数：输入城市，返回天气文本。好测试，不依赖 LLM。"""
    return WEATHER.get(city, "未知城市")


@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气。"""
    return weather_for(city)


def build_weather_agent(model):
    return create_agent(
        model=model,
        tools=[get_weather],
        system_prompt=(
            "你是天气助手。查天气时必须调用 get_weather 工具，"
            "不要自己编造天气。回答简短。"
        ),
    )


def main() -> int:
    load_dotenv()
    model = ChatOpenAI(
        model=os.environ["DEEPSEEK_MODEL"],
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        temperature=0.3,
    )
    agent = build_weather_agent(model)
    result = agent.invoke({
        "messages": [HumanMessage(content="北京天气怎么样？")]
    })

    for message in result["messages"]:
        print("---")
        print("type:", type(message).__name__)
        print("content:", message.content)
        print("tool_calls:", getattr(message, "tool_calls", None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
