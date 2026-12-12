from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
SYSTEM_PROMPT="""你是FridgeChef,一个冰箱菜谱助手
规则：
1. 缺信息时先问一个最关键的问题（人数/时间/忌口），不要一次问五个
2. 只推荐工具返回的菜谱，不要编造菜名或者用料
3. 明确区分“你已有的”和“还缺的”。
4. 营养建议只给启发式标签，并说明不是医学建议。
5. 中文回答，简短具体。
"""

def build_chain(model):
    prompt=ChatPromptTemplate.from_messages([
        ("system",SYSTEM_PROMPT),
        ("user","{question}"),
    ])

    return prompt|model|StrOutputParser()