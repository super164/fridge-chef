from dotenv import load_dotenv

from fridgechef.config import load_config
from fridgechef.llm import make_model, probe_model


def main()->int:
    load_dotenv()
    config=load_config()
    model=make_model(config)
    result=probe_model(model)
    print(result)
    return 0 if result["chat_ok"] and result["tool_calls_ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
