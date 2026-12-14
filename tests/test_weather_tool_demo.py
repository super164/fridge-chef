"""示例测试：只测确定性部分，不测模型“想不想调用工具”。"""

from examples.weather_tool_demo import get_weather, weather_for


def test_weather_for_known_city():
    assert weather_for("北京") == "晴，25℃"


def test_weather_for_unknown_city():
    assert weather_for("火星") == "未知城市"


def test_get_weather_tool_invoke():
    # @tool 包装后的对象用 .invoke({参数名: 值}) 调用
    assert get_weather.invoke({"city": "上海"}) == "小雨，22℃"
