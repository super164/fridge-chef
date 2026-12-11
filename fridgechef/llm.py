from langchain.tools import tool

from fridgechef.config import Config
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

def make_model(config:Config)->ChatOpenAI:
    return ChatOpenAI(
        model =config.model,
        api_key=config.api_key,
        base_url=config.base_url,
        temperature=0.3,
        timeout=30,
        max_retries=2,
    )


def probe_model(model:ChatOpenAI)->dict:
    chat =model.invoke([HumanMessage(content="用一句话介绍一下你自己")])
    @tool
    def ping(city:str)->str:
        """查询天气的工具"""
        return f"{city}：晴，25℃"
    bound=model.bind_tools([ping])
    response =bound.invoke([
        HumanMessage(content="请调用ping工具查询北京天气，必须调用工具")
    ])

    return{
        "chat_ok":bool(chat.content),
        "tool_calls_ok":bool(getattr(response,"tool_calls",[])),
        "model":getattr(model,"model_name","unknown"),
    }
