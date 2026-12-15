"""v1 金标准验收：跑固定的几条问题，断言工具调用和回答性质。"""

import uuid
from pathlib import Path

import yaml
from dotenv import load_dotenv
from langchain_core.messages import AIMessage

from fridgechef.agent import build_agent
from fridgechef.config import load_config
from fridgechef.memory import open_checkpointer, thread_config
from fridgechef.recipes import load_recipes
from fridgechef.tools import build_tools

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = PROJECT_ROOT / "tests" / "eval_queries.yaml"


def run_case(agent, case: dict) -> tuple[str, list[str], list[str]]:
    thread_id = f"eval-{case['id']}-{uuid.uuid4().hex[:8]}"
    result = agent.invoke(
        {"messages": [{"role": "user", "content": case["question"]}]},
        thread_config(thread_id),
    )
    messages = result["messages"]
    answer = str(messages[-1].content)

    tool_names = [
        call["name"]
        for message in messages
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]

    failures: list[str] = []
    expected_tool = case.get("expect_tool")
    if expected_tool and expected_tool not in tool_names:
        failures.append(f"期望调用 {expected_tool}，实际调用 {tool_names}")

    for text in case.get("forbid_answer_text", []):
        if text in answer:
            failures.append(f"回答里出现了禁用词：{text}")

    for text in case.get("expect_answer_not_contains", []):
        if text in answer:
            failures.append(f"回答里出现了不该有的内容：{text}")

    expected_names = case.get("expect_any_recipe_names", [])
    if expected_names and not any(name in answer for name in expected_names):
        failures.append(f"回答没有提到任何期望菜名：{expected_names}")

    return answer, tool_names, failures


def main() -> int:
    load_dotenv()
    config = load_config()
    recipes = load_recipes(config.recipes_path)
    cases = yaml.safe_load(EVAL_PATH.read_text(encoding="utf-8"))

    failures_total = 0
    with open_checkpointer(config.db_path) as saver:
        agent = build_agent(config, tools=build_tools(recipes), checkpointer=saver)
        for case in cases:
            answer, tool_names, failures = run_case(agent, case)
            status = "PASS" if not failures else "FAIL"
            print(f"[{status}] {case['id']}  tools={tool_names}")
            if failures:
                failures_total += 1
                for failure in failures:
                    print(f"  - {failure}")
                print(f"  answer: {answer[:600]}")

    total = len(cases)
    print(f"{total - failures_total}/{total} passed")
    return 0 if failures_total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
