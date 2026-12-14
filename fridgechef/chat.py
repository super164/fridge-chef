import argparse
from dotenv import load_dotenv

from fridgechef import recipes
from fridgechef.agent import build_agent,agent_responder
from fridgechef.config import load_config
from fridgechef.memory import open_checkpointer, thread_config
from fridgechef.prompts import build_chain
from langchain_core.messages import AIMessageChunk

from fridgechef.llm import make_model
from fridgechef.recipes import load_recipes
from fridgechef.tools import build_tools


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FridgeChef CLI")
    parser.add_argument("--once", type=str, default=None, help="只问一句就退出")
    parser.add_argument("--stream", action="store_true", help="流式输出（仅与 --once 一起用）")
    parser.add_argument("--thread", type=str, default="local", help="会话 ID")
    parser.add_argument("--debug",action="store_true",help="打印工具调用")
    return parser.parse_args(argv)

# def model_responder(model):
#     def respond(question :str)->str:
#         response=model.invoke([HumanMessage(content=question)])
#         return response.content
#     return respond

# def chat_responder(chain):
#     def responder(question:str)->str:
#         return chain.invoke({"question":question})
#     return responder

def run_once(responder,question:str)->str:
    return responder(question)

def run_repl(responder,input_fn=input,output_fn=print)->None:
    while True:
        try:
            question=input_fn("你> ")
        except (EOFError,KeyboardInterrupt):
            break
        if question.strip().lower() in {"exit","quit","退出"}:
            break
        output_fn("AI>"+responder(question))

def main(argv:list[str]|None=None)-> int:
    load_dotenv()
    args= parse_args(argv)
    config = load_config()
    recipes=load_recipes(config.recipes_path)
    with open_checkpointer(config.db_path) as saver:
        agent=build_agent(config,tools=build_tools(recipes),checkpointer=saver)
        responder=agent_responder(agent,args.thread,debug=args.debug)
        if args.once is not None:
            if args.stream:
                for chunk,_ in agent.stream(
                    {"messages":[{"role":"user","content":args.once}]},
                    config= thread_config(args.thread),
                    stream_mode="messages",
                ):
                    if isinstance(chunk,AIMessageChunk) and chunk.content:
                        print(chunk.content,end="",flush=True)
                print()
            else:
                print(run_once(responder,args.once))
        else:
            run_repl(responder)
    return 0

    # model = make_model(config)
    # chat=build_chain(model)
    # responder = chat_responder(chat)
    # if args.once is not None:
    #     if args.stream:
    #         for chunk in chat.stream({"question": args.once}):
    #             print(chunk, end="", flush=True)
    #         print()
    #     else:
    #         print(run_once(responder, args.once))
    # else:
    #     run_repl(responder)
    # return 0

if __name__=="__main__":
    raise SystemExit(main())
