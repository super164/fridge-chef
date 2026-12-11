import sys

import argparse
from dotenv import load_dotenv
from fridgechef.config import load_config
from langchain_core.messages import HumanMessage

from fridgechef.llm import make_model

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FridgeChef CLI")
    parser.add_argument("--once", type=str, default=None, help="只问一句就退出")
    parser.add_argument("--thread", type=str, default="local", help="会话 ID")
    return parser.parse_args(argv)

def model_responder(model):
    def respond(question :str)->str:
        response=model.invoke([HumanMessage(content=question)])
        return response.content
    return respond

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
        output_fn(responder(question))

def main(argv:list[str]|None=None)-> int:
    load_dotenv()
    config = load_config()
    args= parse_args(argv)
    model = make_model(config)
    responder = model_responder(model)
    if args.once is not None:
        print(run_once(responder,args.once))
    else:
        run_repl(responder)
    return 0

if __name__=="__main__":
    raise SystemExit(main())