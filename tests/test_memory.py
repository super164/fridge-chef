from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from fridgechef.memory import thread_config


def make_echo_graph():
    def echo(state: MessagesState):
        return {"messages": [AIMessage(content="ok")]}

    builder = StateGraph(MessagesState)
    builder.add_node("echo", echo)
    builder.add_edge(START, "echo")
    builder.add_edge("echo", END)
    return builder.compile(checkpointer=InMemorySaver())


def test_thread_config_shape():
    assert thread_config("abc") == {"configurable": {"thread_id": "abc"}}


def test_same_thread_keeps_history():
    graph = make_echo_graph()
    cfg = thread_config("t1")
    graph.invoke({"messages": [HumanMessage(content="第一句")]}, cfg)
    result = graph.invoke({"messages": [HumanMessage(content="第二句")]}, cfg)
    contents = [m.content for m in result["messages"]]
    assert "第一句" in contents and "第二句" in contents


def test_different_threads_are_isolated():
    graph = make_echo_graph()
    graph.invoke({"messages": [HumanMessage(content="仅限 t1")]}, thread_config("t1"))
    result = graph.invoke({"messages": [HumanMessage(content="t2 的第一句")]}, thread_config("t2"))
    assert [m.content for m in result["messages"]].count("仅限 t1") == 0