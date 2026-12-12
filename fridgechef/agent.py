from fridgechef.config import Config
from fridgechef.llm import make_model
from fridgechef.memory import thread_config
from fridgechef.prompts import SYSTEM_PROMPT
from langchain.agents import create_agent
from langchain_core.messages import BaseMessage,AIMessage,ToolMessage

def build_agent(config:Config,tools:list,checkpointer=None):
    return create_agent(
        model=make_model(config),
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )

def format_tool_trace(messages:list[BaseMessage])->list[str]:
    lines=[]
    for message in messages:
        if isinstance(message,AIMessage)and message.tool_calls:
            for call in message.tool_calls:
                lines.append(f"[tool call] {call['name']}({call['args']})")
        if isinstance(message,ToolMessage):
            lines.append(f"[tool result]{message.name}:{str(message.content)[:200]}")

    return lines

def agent_responder(agent,thread_id:str,debug:bool=False):
    def respond(question:str)->str:
        result=agent.invoke(
            {"messages":[{
                "role":"user",
                "content":question
            }]},
            thread_config(thread_id)
        )
        if debug:
            for line in format_tool_trace(result["messages"]):
                print(line)
        return result["messages"][-1].content
    return respond
