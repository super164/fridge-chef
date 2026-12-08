# FridgeChef v1 Implementation Plan（阶段 0–3）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Execution mode for this project:** 导师模式 A（见设计文档 §11）。用户写核心代码；Claude 只执行标记为 `[脚手架]` 的任务，并对其余任务做讲解、review、最小提示。不要用 subagent 代替用户完成核心任务。

**Goal:** 做出一个命令行菜谱助手：接入 DeepSeek、记住对话与忌口、按现有食材推荐菜并列出缺料。

**Architecture:** 分层演进：`config/llm` 负责模型接入 → `chat` 负责 CLI → `create_agent` + SQLite checkpointer 负责记忆 → `recipes/matching/tools` 提供确定性的食材匹配 → LLM 只负责调用工具和用人话解释。v1 不做 RAG、Web、金额计算。

**Tech Stack:** Python 3.12.14（uv 提供的 CPython）、LangChain 1.5.2、`langchain-openai`（DeepSeek 的 OpenAI 兼容接口）、LangGraph 1.2.25、`langgraph-checkpoint-sqlite`、Pydantic 2、pytest、PyYAML。

**Spec:** `docs/superpowers/specs/2026-12-08-fridge-chef-design.md`

## Global Constraints

- Python 3.12.14（uv 提供的 CPython；LangChain 1.5 要求 ≥3.11）；Windows 11；所有文件读写显式 `encoding="utf-8"`；如控制台中文乱码，先设 `$env:PYTHONUTF8="1"`。
- 版本：`langchain==1.5.2`、`langchain-openai==1.8.8`、`langgraph==1.2.25`；`langgraph-checkpoint-sqlite` 安装后把实际版本写进 `requirements.lock.txt`。
- DeepSeek：`base_url=https://api.deepseek.com`，Key 与模型名只从 `.env` 读；模型名以用户控制台为准，禁止硬编码猜测。
- 不使用旧 API：`LLMChain`、`ConversationChain`、`RetrievalQA`、`AgentExecutor`、`langchain-classic`。
- 不编造数据：菜谱缺 `minutes`/`difficulty` 就存 `null` 并在结果里标注；不计算金额；不建替代表。
- 数据许可：HowToCook（Unlicense）；README 保留来源与许可说明；`data/raw/` 不提交。
- v1 只做命令行；RAG、LangGraph 显式图、Web、部署留到后续计划。
- 每个任务结束跑测试并提交；提交前确认 `.env`、`*.db`、`data/raw/` 未被跟踪。

## Review Focus

1. **中文食材别名与数量修饰**（“半棵白菜”“番茄”“鸡蛋 3 个”）——归一化错了，覆盖率和缺料清单就会错。Task 7 的 `test_normalize_ingredient` 覆盖。
2. **口语忌口**（“不吃辣”）——只按字面排除“辣”会漏掉豆瓣酱、辣椒油、花椒。Task 8 的 `test_avoid_spicy_expands` 覆盖。
3. **菜谱缺时长/难度**——不能静默过滤，也不能编造。Task 8 的 `test_unknown_minutes_included_with_flag` 覆盖。
4. **模型不调工具、直接编菜名**——Task 9 的 trace 测试 + Task 10 的 eval 断言 `find_recipes` 被调用；系统提示词禁止发明菜谱。
5. **记忆串会话/重启丢失**——Task 4 的 thread 隔离测试 + SQLite 重启验收。

## Working Agreement

- Task 0、5、6 标 `[脚手架]`，由 Claude 执行；其余任务由用户写，Claude review。
- 确定性逻辑（config、归一化、匹配、工具包装）走 TDD；LLM 行为用验收脚本/金标准查询，不做脆弱的单元测试。
- 卡住超过约 20 分钟再看“提示阶梯”的第 3 级；第 3 级只给最小代码片段。
- 每个任务结束写 3–5 行 `docs/learning-notes/stage-N.md`。

---

### Task 0: 项目骨架与依赖 `[脚手架]`

**Files:**
- Create: `.gitignore`、`.env.example`、`requirements.txt`、`README.md`、`fridgechef/__init__.py`、`tests/__init__.py`、`scripts/__init__.py`、`docs/learning-notes/.gitkeep`

**Interfaces:**
- Produces: 可安装的项目骨架；`.env` 模板；依赖清单。

- [ ] **Step 1: 创建骨架文件**

同时创建空的 `fridgechef/__init__.py`、`tests/__init__.py`、`scripts/__init__.py`。

`.gitignore` 至少包含：

```gitignore
.env
.venv/
__pycache__/
*.pyc
.pytest_cache/
data/raw/
data/chroma/
*.db
```

`.env.example`：

```dotenv
DEEPSEEK_API_KEY=sk-your-key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=your-model-name
FRIDGECHEF_DB=data/fridgechef.db
FRIDGECHEF_RECIPES=data/recipes.json
```

`requirements.txt`：

```text
langchain==1.5.2
langchain-openai==1.8.8
langgraph==1.2.25
langgraph-checkpoint-sqlite
python-dotenv
pydantic
pytest
pyyaml
```

- [ ] **Step 2: 初始化 git 与项目 venv**

本机 `py -3.12` 找不到 uv 提供的 Python，用完整路径创建 venv：

```powershell
cd E:\Python_code\fridge-chef
git init
& "C:\Users\26960\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip freeze > requirements.lock.txt
```

- [ ] **Step 3: 让用户创建 `.env`**

复制 `.env.example` 为 `.env`，填入真实 Key 和模型名。不要在聊天里贴 Key。

- [ ] **Step 4: 验证导入**

Run: `python -c "import langchain, langgraph, langchain_openai, pytest; print('ok')"`
Expected: `ok`

- [ ] **Step 5: 提交**

```bash
git add .gitignore .env.example requirements.txt requirements.lock.txt README.md fridgechef tests scripts docs
git commit -m "chore: scaffold fridge-chef project"
```

**Acceptance:** `git status` 不显示 `.env`；导入检查输出 `ok`。

---

### Task 1: 配置、模型工厂与连通性探针（阶段 0 前置）

**Learning:**
- 目标：把“配置”和“模型调用”分开，让测试不依赖网络与真实 Key。
- 阅读：菜鸟教程“环境搭建”“LangChain DeepSeek”“模型调用”。
- 提示阶梯：① 先写 `load_config(env)` 的纯函数测试；② 模型用 `ChatOpenAI(model=..., api_key=..., base_url=...)`；③ 探针里用 `model.bind_tools([ping]).invoke(...)` 检查 `tool_calls`。
- Review：为什么 `load_config` 要接受 `env` 参数？为什么模型名必须来自 `.env`？

**Files:**
- Create: `fridgechef/config.py`、`fridgechef/llm.py`、`tests/test_config.py`、`tests/test_llm.py`、`scripts/check_env.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Config: api_key: str; base_url: str; model: str; db_path: Path; recipes_path: Path`
  - `class ConfigError(Exception)`
  - `load_config(env: Mapping[str, str] | None = None) -> Config`
  - `make_model(config: Config) -> ChatOpenAI`
  - `probe_model(model) -> dict`，键为 `chat_ok: bool`、`tool_calls_ok: bool`、`model: str`

- [ ] **Step 1: 写失败的配置测试**

```python
# tests/test_config.py
from pathlib import Path
import pytest
from fridgechef.config import ConfigError, load_config

def test_load_config_reads_required_values():
    cfg = load_config({
        "DEEPSEEK_API_KEY": "sk-test",
        "DEEPSEEK_MODEL": "model-x",
    })
    assert cfg.api_key == "sk-test"
    assert cfg.model == "model-x"
    assert cfg.base_url == "https://api.deepseek.com"
    assert cfg.db_path == Path("data/fridgechef.db")
    assert cfg.recipes_path == Path("data/recipes.json")

def test_missing_api_key_raises_clear_error():
    with pytest.raises(ConfigError, match="DEEPSEEK_API_KEY"):
        load_config({"DEEPSEEK_MODEL": "model-x"})

def test_blank_api_key_raises_clear_error():
    with pytest.raises(ConfigError, match="DEEPSEEK_API_KEY"):
        load_config({"DEEPSEEK_API_KEY": "   ", "DEEPSEEK_MODEL": "model-x"})
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_config.py -v`
Expected: FAIL（`ModuleNotFoundError` 或 `ImportError`）

- [ ] **Step 3: 实现 `config.py`**

规则：`DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL` 必填；空白视为缺失；`DEEPSEEK_BASE_URL` 默认 `https://api.deepseek.com`；`FRIDGECHEF_DB` 默认 `data/fridgechef.db`；`FRIDGECHEF_RECIPES` 默认 `data/recipes.json`。`env=None` 时使用 `os.environ`；传入 mapping 时只用它，不回退到 `os.environ`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_config.py -v`
Expected: 3 passed

- [ ] **Step 5: 写模型工厂测试**

```python
# tests/test_llm.py
from pathlib import Path
from fridgechef.config import Config
from fridgechef.llm import make_model

def test_make_model_uses_config_values():
    cfg = Config(
        api_key="sk-test",
        base_url="https://api.deepseek.com",
        model="model-x",
        db_path=Path("data/fridgechef.db"),
        recipes_path=Path("data/recipes.json"),
    )
    model = make_model(cfg)
    assert model.model_name == "model-x"
```

- [ ] **Step 6: 实现 `make_model` 与 `probe_model`**

`make_model` 返回 `ChatOpenAI(model=cfg.model, api_key=cfg.api_key, base_url=cfg.base_url, temperature=0.3, timeout=30, max_retries=2)`。`probe_model` 先普通对话，再绑定一个 `ping(city: str)` 工具并确认返回 `tool_calls`。

- [ ] **Step 7: 写 `scripts/check_env.py` 并实测**

Run: `python -m scripts.check_env`
Expected: 打印 `{"chat_ok": true, "tool_calls_ok": true, "model": "..."}`，退出码 0。若 `tool_calls_ok` 为 false，依次尝试控制台里的其他模型名，把可用者写进 `.env` 和 README；仍失败则把 `make_model` 换成 `ChatDeepSeek`（`langchain-deepseek`）再试。

- [ ] **Step 8: 提交**

```bash
git add fridgechef/config.py fridgechef/llm.py tests/test_config.py tests/test_llm.py scripts/check_env.py
git commit -m "feat: add config, model factory, and connectivity probe"
```

**Acceptance:** `pytest tests/test_config.py tests/test_llm.py -v` 全绿；`python scripts/check_env.py` 的 `chat_ok` 与 `tool_calls_ok` 都为 true。

---

### Task 2: 裸对话 CLI（阶段 0）

**Learning:**
- 目标：不借助 agent，直接“消息进、消息出”，看清模型调用。
- 阅读：菜鸟教程“消息类型”“常用参数”。
- 提示阶梯：① 先测 `parse_args`，再测 `run_repl`；② `HumanMessage(content=question)`；③ 回复取 `response.content`。
- Review：`run_repl` 应不应该自己保存历史？为什么先不保存？

**Files:**
- Create: `fridgechef/chat.py`、`tests/test_chat.py`

**Interfaces:**
- Produces:
  - `parse_args(argv: list[str] | None = None) -> argparse.Namespace`（`--once`、`--thread`，默认 `local`）
  - `model_responder(model) -> Callable[[str], str]`
  - `run_once(responder: Callable[[str], str], question: str) -> str`
  - `run_repl(responder: Callable[[str], str], input_fn=input, output_fn=print) -> None`
  - `main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: 写失败的 CLI 测试**

```python
# tests/test_chat.py
from fridgechef.chat import parse_args, run_once, run_repl

def test_parse_args_once():
    args = parse_args(["--once", "你好"])
    assert args.once == "你好"
    assert args.thread == "local"

def test_run_once_returns_responder_output():
    assert run_once(lambda q: f"echo:{q}", "你好") == "echo:你好"

def test_run_repl_prints_and_exits_on_exit_command():
    outputs = []
    inputs = iter(["第一句", "exit"])
    run_repl(lambda q: f"reply:{q}", input_fn=lambda _: next(inputs), output_fn=outputs.append)
    assert outputs == ["reply:第一句"]
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_chat.py -v`
Expected: FAIL（模块不存在）

- [ ] **Step 3: 实现 `chat.py`（阶段 0 版）**

`run_repl` 打印 `你> ` 提示；读到 `exit`/`quit`/`退出`/`EOFError` 时结束；只输出 responder 的返回，不自行保存历史。`main` 调用 `load_dotenv()`、`load_config()`、`make_model()`，构造 `model_responder`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_chat.py -v`
Expected: 3 passed

- [ ] **Step 5: 真实 API 验收**

Run: `python -m fridgechef.chat --once "你好，你是谁？"`
Expected: 打印一段非空中文回复。

Run: `python -m fridgechef.chat`，输入两轮问题，再输入 `exit`。
Expected: 能连续回答；第二轮不要求记住第一轮（本阶段还没有记忆）。

- [ ] **Step 6: 提交**

```bash
git add fridgechef/chat.py tests/test_chat.py
git commit -m "feat: add bare chat CLI"
```

**Acceptance:** 测试全绿；`--once` 与交互模式都能得到回复。

---

### Task 3: 人设 + 最小 LCEL + 流式（阶段 1）

**Learning:**
- 目标：用 `prompt | model | parser` 把“人设”固定下来；认识 Runnable 的 `invoke`/`stream`。
- 阅读：菜鸟教程“提示词”“系统提示词”“流式输出”。
- 提示阶梯：① 先写 `SYSTEM_PROMPT` 的三条硬规则；② `ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("user", "{question}")])`；③ `StrOutputParser()`。
- Review：LCEL 在这里解决了什么？为什么它不适合写 agent 循环？

**Files:**
- Create: `fridgechef/prompts.py`、`tests/test_prompts.py`
- Modify: `fridgechef/chat.py`

**Interfaces:**
- Produces:
  - `SYSTEM_PROMPT: str`
  - `build_chain(model) -> Runnable`
  - `chain_responder(chain) -> Callable[[str], str]`
  - `main` 支持 `--stream`（仅与 `--once` 组合）

- [ ] **Step 1: 写失败的人设与链测试**

```python
# tests/test_prompts.py
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from fridgechef.prompts import SYSTEM_PROMPT, build_chain

def test_system_prompt_has_hard_rules():
    assert "FridgeChef" in SYSTEM_PROMPT
    assert "缺" in SYSTEM_PROMPT
    assert "不要编造" in SYSTEM_PROMPT or "不编造" in SYSTEM_PROMPT

def test_build_chain_returns_model_text():
    model = FakeListChatModel(responses=["今晚可以做西红柿炒鸡蛋"])
    assert build_chain(model).invoke({"question": "吃什么"}) == "今晚可以做西红柿炒鸡蛋"
```

> 若当前版本没有 `FakeListChatModel`，在 `tests/fakes.py` 写一个返回固定 `AIMessage` 的 `BaseChatModel` 子类；测试目标不变。

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_prompts.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 `prompts.py` 与 `build_chain`**

`SYSTEM_PROMPT` 必须包含：身份 FridgeChef；缺信息先问一个最关键问题；只推荐工具返回的菜谱、不编造；明确区分已有与缺料；营养建议只给启发式标签。`build_chain` 返回 `prompt | model | StrOutputParser()`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_prompts.py -v`
Expected: 2 passed

- [ ] **Step 5: 接入 `chat.py` 并实现 `--stream`**

`model_responder` 改为 `chain_responder(build_chain(model))`。`--stream` 仅支持 `--once`：逐块打印，结束时换行；交互模式暂不流式（第 6 阶段再补）。

- [ ] **Step 6: 真实 API 验收**

Run: `python -m fridgechef.chat --once "你是谁？"`
Expected: 回复体现 FridgeChef 人设。

Run: `python -m fridgechef.chat --once --stream "我有鸡蛋和西红柿"`
Expected: 逐字输出，不报错。

- [ ] **Step 7: 提交**

```bash
git add fridgechef/prompts.py fridgechef/chat.py tests/test_prompts.py
git commit -m "feat: add FridgeChef persona and streaming"
```

**Acceptance:** 测试全绿；人设与流式验收通过。

---

### Task 4: Agent 与记忆（阶段 2）

**Learning:**
- 目标：用 `create_agent` + checkpointer 让同一 `thread_id` 记住上下文；理解“记忆不在 chat.py 里，而在图状态里”。
- 阅读：菜鸟教程“对话记忆 Checkpointer”“Agent 工作流程”。
- 提示阶梯：① 先测 `thread_config`；② 用 `InMemorySaver` + 一个最小 `StateGraph` 验证 thread 隔离；③ 再接 `SqliteSaver`。
- Review：`thread_id` 换成另一个值，历史为什么隔离？重启后历史在哪？

**Files:**
- Create: `fridgechef/memory.py`、`fridgechef/agent.py`、`tests/test_memory.py`
- Modify: `fridgechef/chat.py`

**Interfaces:**
- Produces:
  - `thread_config(thread_id: str) -> dict`
  - `@contextmanager open_checkpointer(db_path: Path) -> Iterator[BaseCheckpointSaver]`
  - `build_agent(config: Config, tools: list, checkpointer=None) -> CompiledStateGraph`
  - `agent_responder(agent, thread_id: str, debug: bool = False) -> Callable[[str], str]`
  - `format_tool_trace(messages: list[BaseMessage]) -> list[str]`（本阶段可先返回空列表，Task 9 实现）

- [ ] **Step 1: 写失败的记忆测试**

```python
# tests/test_memory.py
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from fridgechef.memory import thread_config

def test_thread_config_shape():
    assert thread_config("abc") == {"configurable": {"thread_id": "abc"}}

def test_same_thread_keeps_history():
    def echo(state: MessagesState):
        return {"messages": [AIMessage(content="ok")]}
    builder = StateGraph(MessagesState)
    builder.add_node("echo", echo)
    builder.add_edge(START, "echo")
    builder.add_edge("echo", END)
    graph = builder.compile(checkpointer=InMemorySaver())
    cfg = thread_config("t1")
    graph.invoke({"messages": [HumanMessage(content="第一句")]}, cfg)
    result = graph.invoke({"messages": [HumanMessage(content="第二句")]}, cfg)
    contents = [m.content for m in result["messages"]]
    assert "第一句" in contents and "第二句" in contents

def test_different_threads_are_isolated():
    def echo(state: MessagesState):
        return {"messages": [AIMessage(content="ok")]}
    builder = StateGraph(MessagesState)
    builder.add_node("echo", echo)
    builder.add_edge(START, "echo")
    builder.add_edge("echo", END)
    graph = builder.compile(checkpointer=InMemorySaver())
    graph.invoke({"messages": [HumanMessage(content="仅限 t1")]}, thread_config("t1"))
    result = graph.invoke({"messages": [HumanMessage(content="t2 的第一句")]}, thread_config("t2"))
    assert [m.content for m in result["messages"]].count("仅限 t1") == 0
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_memory.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 `memory.py` 与 `agent.py`**

`open_checkpointer` 用 `SqliteSaver.from_conn_string(str(db_path))`，并在 `db_path.parent` 不存在时创建目录。`build_agent` 调用 `create_agent(model=make_model(config), tools=tools, system_prompt=SYSTEM_PROMPT, checkpointer=checkpointer)`。`agent_responder` 用 `agent.invoke({"messages": [{"role": "user", "content": q}]}, thread_config(thread_id))`，返回最后一条消息的 `content`。

> 若已安装的 `langgraph-checkpoint-sqlite` 没有 `from_conn_string`，用 `SqliteSaver(sqlite3.connect(str(db_path), check_same_thread=False))` 并在 `finally` 里关闭连接；测试仍用 `InMemorySaver`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_memory.py -v`
Expected: 3 passed

- [ ] **Step 5: 接入 CLI**

`main` 用 `with open_checkpointer(config.db_path) as saver:` 包住 REPL；`--thread` 传给 `agent_responder`。默认 `local`。

`--stream` 与 `--once` 组合时，用 `agent.stream(..., stream_mode="messages")` 打印 `AIMessageChunk.content`；交互模式仍不流式。

- [ ] **Step 6: 重启记忆验收**

Run: `python -m fridgechef.chat --thread demo`
输入：`我不吃香菜`；退出；重新运行同一命令；输入：`我刚才说了什么忌口？`
Expected: 回答提到香菜/不吃香菜。再换 `--thread other` 问同一句，Expected: 不知道。

- [ ] **Step 7: 提交**

```bash
git add fridgechef/memory.py fridgechef/agent.py fridgechef/chat.py tests/test_memory.py
git commit -m "feat: add agent memory with sqlite checkpointer"
```

**Acceptance:** 测试全绿；同 thread 重启记得，不同 thread 隔离。

---

### Task 5: 获取 HowToCook 数据 `[脚手架]`

**Learning:**
- 目标：搞清真实菜谱的 Markdown 结构，为解析器定规则。
- 阅读：HowToCook 仓库 README（Unlicense）。
- Review：哪些章节是原料、哪些是份量、哪些是步骤？工具名混在原料里怎么办？

**Files:**
- Create: `scripts/fetch_howtocook.py`、`docs/data-notes.md`
- Data: `data/raw/HowToCook/`（gitignored）

**Interfaces:**
- Produces: 本地 HowToCook 仓库副本；`docs/data-notes.md` 记录 5 个样本的章节结构。

- [ ] **Step 1: 写下载脚本**

脚本用 `subprocess.run(["git", "clone", "--depth", "1", "https://github.com/Anduin2017/HowToCook.git", "data/raw/HowToCook"], check=True)`；已存在则跳过；把日期与来源写入 `data/raw/HowToCook/FETCHED.txt`。

- [ ] **Step 2: 运行并检查**

Run: `python -m scripts.fetch_howtocook`
Expected: `data/raw/HowToCook/dishes/` 存在。

- [ ] **Step 3: 抽样 5 篇写笔记**

至少包含 `dishes/vegetable_dish/西红柿炒鸡蛋.md`，另选 4 篇不同分类。`docs/data-notes.md` 记录：标题格式、`## 必备原料和工具`、`## 计算`、`## 操作`、`## 附加内容`、原料与份量分离、工具名混入、可能的缺失字段。

- [ ] **Step 4: 提交**

```bash
git add scripts/fetch_howtocook.py docs/data-notes.md
git commit -m "chore: fetch HowToCook dataset"
```

**Acceptance:** 本地数据存在；笔记覆盖 5 篇；`data/raw/` 未被 git 跟踪。

---

### Task 6: 解析 HowToCook → recipes.json `[脚手架，用户至少改一条规则]`

**Learning:**
- 目标：把“人看的 Markdown”变成“程序能算的结构化 JSON”；理解数据质量决定 Agent 上限。
- 提示：`必备原料和工具` 给名字，`计算` 给份量；用 `name` 归一化后合并；`操作` 给步骤；`附加内容` 给提示。
- Review：为什么不能把 `计算` 里的公式直接当数值算？为什么解析失败要写报告而不是丢弃？

**Files:**
- Create: `scripts/build_recipes.py`、`tests/test_build_recipes.py`
- Data: `data/recipes.json`、`data/parse_report.json`

**Interfaces:**
- Produces:
  - `parse_recipe(md_path: Path, root: Path) -> dict | None`
  - `build_all(raw_root: Path, out_path: Path, report_path: Path) -> dict`

`parse_recipe` 返回的字典字段：`id`、`name`、`category`、`ingredients`（`name`/`amount`/`optional`）、`steps`、`servings`、`servings_estimated`、`minutes`、`difficulty`、`tips`、`source_path`。

- [ ] **Step 1: 写解析器测试**

```python
# tests/test_build_recipes.py
from pathlib import Path
from scripts.build_recipes import parse_recipe

SAMPLE = """# 西红柿炒鸡蛋的做法

## 必备原料和工具

- 西红柿
- 鸡蛋
- 食用油
- 盐

## 计算

每次制作前需要确定计划做几份。一份正好够 1 个人食用

- 西红柿 = 1 个（约 180g） * 份数
- 鸡蛋 = 1.5 个 * 份数，向上取整
- 食用油 = 4ml * 鸡蛋/个

## 操作

- 开水烫表皮，然后将西红柿放入冷水，剥去外皮
- 打散鸡蛋，加盐

## 附加内容

- 快速做法：直接与鸡蛋一起翻炒
"""

def test_parse_recipe_extracts_fields(tmp_path: Path):
    md = tmp_path / "dishes" / "vegetable_dish" / "西红柿炒鸡蛋.md"
    md.parent.mkdir(parents=True)
    md.write_text(SAMPLE, encoding="utf-8")
    recipe = parse_recipe(md, tmp_path)
    assert recipe["name"] == "西红柿炒鸡蛋"
    assert recipe["category"] == "vegetable_dish"
    assert [i["name"] for i in recipe["ingredients"]] == ["西红柿", "鸡蛋", "食用油", "盐"]
    amounts = {i["name"]: i["amount"] for i in recipe["ingredients"]}
    assert amounts["西红柿"].startswith("1 个")
    assert recipe["steps"][0].startswith("开水烫表皮")
    assert recipe["tips"]
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_build_recipes.py -v`
Expected: FAIL

- [ ] **Step 3: 实现解析器（Claude 给第一版）**

规则：遍历 `dishes/**/*.md`，跳过 `README.md` 与 `template/`；按 `##` 切章节；原料取 `必备原料和工具` 的列表项，过滤工具词（锅、铲、刀、碗、盘、筷子、烤箱、电饭煲等）；份量取 `计算` 中 `名字 = 份量` 的行，按归一化名字合并；步骤取 `操作` 的非空列表项；`servings` 用正则匹配“一份……N 个人”，否则默认 2 且 `servings_estimated=true`；`minutes`/`difficulty` 没有就不填 `null`；`id` 用相对路径去掉 `.md`；解析失败写入 `parse_report.json`。

- [ ] **Step 4: 用户改一条规则并跑通**

用户至少修改一条（例如补充工具词或调整份量匹配），再运行：

Run: `pytest tests/test_build_recipes.py -v`
Expected: PASS

- [ ] **Step 5: 生成全量数据**

Run: `python -m scripts.build_recipes`
Expected: 生成 `data/recipes.json` 与 `data/parse_report.json`；解析成功率 ≥ 80%，每条至少 1 个原料、1 个步骤。

- [ ] **Step 6: 提交**

```bash
git add scripts/build_recipes.py tests/test_build_recipes.py tests/fixtures data/recipes.json data/parse_report.json
git commit -m "feat: parse HowToCook markdown into recipes.json"
```

**Acceptance:** 测试通过；`data/recipes.json` 可被 Python 读取；报告里失败原因可读。

---

### Task 7: 菜谱加载与食材归一化（阶段 3）

**Learning:**
- 目标：把“半棵白菜”“番茄”“鸡蛋 3 个”变成可比较的食材名。
- 阅读：菜鸟教程“@tool”（先看工具如何描述参数，为 Task 9 铺垫）。
- 提示阶梯：① 先列出 10 个同义词和 10 个量词；② 用 `re.sub` 处理前后缀；③ 归一化后再查同义词表。
- Review：为什么“番茄”和“西红柿”要合并？“包菜”和“白菜”要不要合并？

**Files:**
- Create: `fridgechef/recipes.py`、`tests/test_recipes.py`
- Data: `tests/fixtures/recipes_min.json`

**Interfaces:**
- Produces:
  - `class Ingredient(BaseModel): name: str; amount: str = ""; optional: bool = False`
  - `class Recipe(BaseModel): id: str; name: str; category: str; ingredients: list[Ingredient]; steps: list[str]; servings: int = 2; servings_estimated: bool = True; minutes: int | None = None; difficulty: str | None = None; tips: list[str] = []; source_path: str = ""`
  - `load_recipes(path: Path) -> list[Recipe]`
  - `normalize_ingredient(raw: str) -> str`
  - `SYNONYMS: dict[str, str]`

- [ ] **Step 1: 创建 fixture 并写失败的归一化测试**

`tests/fixtures/recipes_min.json`：

```json
[
  {"id":"tomato-egg","name":"西红柿炒鸡蛋","category":"vegetable_dish","ingredients":[{"name":"西红柿","amount":"2 个"},{"name":"鸡蛋","amount":"3 个"}],"steps":["打蛋","翻炒"],"servings":2,"servings_estimated":true,"minutes":15,"difficulty":"简单","tips":[],"source_path":"dishes/vegetable_dish/西红柿炒鸡蛋.md"},
  {"id":"cabbage","name":"手撕包菜","category":"vegetable_dish","ingredients":[{"name":"包菜","amount":"半棵"}],"steps":["手撕","翻炒"],"servings":2,"servings_estimated":true,"minutes":null,"difficulty":null,"tips":[],"source_path":"dishes/vegetable_dish/手撕包菜.md"}
]
```

然后写：

```python
# tests/test_recipes.py
import pytest
from pathlib import Path
from fridgechef.recipes import load_recipes, normalize_ingredient

@pytest.mark.parametrize("raw,expected", [
    ("半棵白菜", "白菜"),
    ("2 个西红柿", "西红柿"),
    ("番茄", "西红柿"),
    ("马铃薯", "土豆"),
    ("一小把香菜", "香菜"),
    ("鸡蛋 3 个", "鸡蛋"),
    (" 豆腐 ", "豆腐"),
])
def test_normalize_ingredient(raw, expected):
    assert normalize_ingredient(raw) == expected

def test_load_recipes_reads_fixture():
    recipes = load_recipes(Path("tests/fixtures/recipes_min.json"))
    assert len(recipes) == 2
    assert recipes[0].name == "西红柿炒鸡蛋"
    assert recipes[0].ingredients[0].name == "西红柿"
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_recipes.py -v`
Expected: FAIL

- [ ] **Step 3: 实现模型、加载与归一化**

归一化顺序：去首尾空白 → 去开头数量/量词（支持“半/一/两/几/一小把/约/大概/大小”）→ 去结尾数量/量词 → 查 `SYNONYMS`。至少覆盖：番茄→西红柿、马铃薯/洋芋→土豆、圆白菜/包菜→包菜（不要把包菜并为白菜）、小葱/大葱→葱、蒜头→蒜、生姜→姜。`load_recipes` 用 `Recipe.model_validate` 校验，读文件用 `encoding="utf-8"`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_recipes.py -v`
Expected: 8 passed

- [ ] **Step 5: 用真实数据冒烟**

Run: `python -c "from pathlib import Path; from fridgechef.recipes import load_recipes; print(len(load_recipes(Path('data/recipes.json'))))"`
Expected: 打印数量 > 100；无校验异常。

- [ ] **Step 6: 提交**

```bash
git add fridgechef/recipes.py tests/test_recipes.py tests/fixtures/recipes_min.json
git commit -m "feat: load recipes and normalize ingredients"
```

**Acceptance:** 测试全绿；真实 `recipes.json` 可加载。

---

### Task 8: 食材覆盖率匹配（阶段 3 核心）

**Learning:**
- 目标：用确定性的集合运算算出“能做什么、缺什么”，而不是靠向量相似度猜。
- 提示阶梯：① 先定义 `MatchResult`；② 必需 = `optional=False`；③ 常备调料单独一个集合。
- Review：为什么 `coverage` 只算必需食材？为什么时长未知的菜不直接丢掉？

**Files:**
- Create: `fridgechef/matching.py`、`tests/test_matching.py`

**Interfaces:**
- Produces:
  - `class MatchResult(BaseModel): recipe_id: str; name: str; minutes: int | None; difficulty: str | None; coverage: float; matched: list[str]; missing_required: list[str]; missing_optional: list[str]; time_unknown: bool`
  - `PANTRY: set[str]`
  - `AVOID_MAP: dict[str, list[str]]`
  - `expand_avoid(avoid: list[str]) -> set[str]`
  - `match_recipes(recipes: list[Recipe], have: list[str], max_minutes: int | None = None, avoid: list[str] | None = None, limit: int = 5) -> list[MatchResult]`

- [ ] **Step 1: 写失败的匹配测试**

```python
# tests/test_matching.py
import pytest
from fridgechef.recipes import Ingredient, Recipe
from fridgechef.matching import match_recipes

@pytest.fixture
def recipes():
    return [
        Recipe(id="tomato-egg", name="西红柿炒鸡蛋", category="vegetable_dish",
               ingredients=[Ingredient(name="西红柿"), Ingredient(name="鸡蛋"),
                            Ingredient(name="盐"), Ingredient(name="葱", optional=True)],
               steps=["..."], minutes=15, difficulty="简单"),
        Recipe(id="cabbage", name="手撕包菜", category="vegetable_dish",
               ingredients=[Ingredient(name="包菜"), Ingredient(name="干辣椒")],
               steps=["..."], minutes=None),
        Recipe(id="mapo", name="麻婆豆腐", category="meat_dish",
               ingredients=[Ingredient(name="豆腐"), Ingredient(name="豆瓣酱"),
                            Ingredient(name="花椒")],
               steps=["..."], minutes=20),
    ]

def test_exact_match_has_no_missing_required(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"])[0]
    assert result.recipe_id == "tomato-egg"
    assert result.missing_required == []
    assert result.missing_optional == ["葱"]
    assert result.coverage == 1.0

def test_missing_required_is_listed(recipes):
    result = match_recipes(recipes, ["包菜"])[0]
    assert result.recipe_id == "cabbage"
    assert result.missing_required == ["干辣椒"]

def test_pantry_staples_are_assumed(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"])[0]
    assert "盐" not in result.missing_required

def test_avoid_spicy_expands_to_ingredients(recipes):
    result = match_recipes(recipes, ["包菜"], avoid=["辣"])
    assert all(r.recipe_id != "cabbage" for r in result)

def test_unknown_minutes_included_with_flag(recipes):
    result = match_recipes(recipes, ["包菜"], max_minutes=10)[0]
    assert result.recipe_id == "cabbage"
    assert result.time_unknown is True

def test_known_over_time_is_filtered(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"], max_minutes=10)
    assert all(r.recipe_id != "tomato-egg" for r in result)
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_matching.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 `matching.py`**

规则：`PANTRY = {"油", "盐", "生抽", "老抽", "醋", "糖", "料酒", "淀粉"}`；`AVOID_MAP` 至少把“辣”展开为 `{"辣椒", "干辣椒", "花椒", "豆瓣酱", "辣椒油"}`，把“香菜”展开为 `{"香菜"}`；`have` 与菜谱食材都先 `normalize_ingredient`；命中 `avoid` 的菜直接排除；`max_minutes` 只过滤已知时长，未知时长保留并标 `time_unknown=True`；排序键为 `(missing_required 数量, -coverage, minutes 或无穷大, 难度)`；`limit` 截断。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_matching.py -v`
Expected: 6 passed

- [ ] **Step 5: 提交**

```bash
git add fridgechef/matching.py tests/test_matching.py
git commit -m "feat: match recipes by ingredient coverage"
```

**Acceptance:** 测试全绿。

---

### Task 9: 工具接入 Agent + 调试轨迹（阶段 3 完成）

**Learning:**
- 目标：把确定性函数包成 `@tool`，让模型自己决定何时调用；工具只返回摘要，完整步骤按需取。
- 阅读：菜鸟教程“@tool”“工具高级特性”“create_agent()”“Agent 工作流程”。
- 提示阶梯：① 先测 `build_tools` 的 `invoke`；② docstring 写清参数与用途；③ 用 `format_tool_trace` 检查 `AIMessage.tool_calls`。
- Review：为什么 `find_recipes` 不直接返回完整步骤？docstring 对模型调用有什么影响？

**Files:**
- Create: `fridgechef/tools.py`、`tests/test_tools.py`
- Modify: `fridgechef/agent.py`、`fridgechef/chat.py`、`fridgechef/prompts.py`、`tests/test_agent_trace.py`

**Interfaces:**
- Produces:
  - `build_tools(recipes: list[Recipe]) -> list[BaseTool]`，工具名固定为 `find_recipes` 与 `get_recipe`
  - `format_tool_trace(messages: list[BaseMessage]) -> list[str]`
  - `agent_responder(..., debug: bool = False)` 在 debug 时打印轨迹

- [ ] **Step 1: 写失败的工具测试**

```python
# tests/test_tools.py
from langchain_core.messages import AIMessage, ToolMessage
from fridgechef.recipes import Ingredient, Recipe
from fridgechef.tools import build_tools
from fridgechef.agent import format_tool_trace

RECIPES = [
    Recipe(id="tomato-egg", name="西红柿炒鸡蛋", category="vegetable_dish",
           ingredients=[Ingredient(name="西红柿"), Ingredient(name="鸡蛋")],
           steps=["打蛋", "翻炒"], minutes=15, difficulty="简单"),
]

def test_build_tools_exposes_two_tools():
    names = [t.name for t in build_tools(RECIPES)]
    assert names == ["find_recipes", "get_recipe"]

def test_find_recipes_returns_summary_with_missing():
    tool = build_tools(RECIPES)[0]
    result = tool.invoke({"have": ["鸡蛋"]})
    assert result[0]["recipe_id"] == "tomato-egg"
    assert result[0]["missing_required"] == ["西红柿"]

def test_get_recipe_returns_full_steps():
    tool = build_tools(RECIPES)[1]
    result = tool.invoke({"recipe_id": "tomato-egg"})
    assert result["steps"] == ["打蛋", "翻炒"]

def test_format_tool_trace_names_calls_and_results():
    ai = AIMessage(content="", tool_calls=[{"name": "find_recipes", "args": {"have": ["鸡蛋"]}, "id": "1"}])
    tool = ToolMessage(content="[...]", tool_call_id="1", name="find_recipes")
    trace = format_tool_trace([ai, tool])
    assert "find_recipes" in trace[0]
    assert "鸡蛋" in trace[0]
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_tools.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 `tools.py` 与 `format_tool_trace`**

`find_recipes(have: list[str], max_minutes: int | None = None, avoid: list[str] | None = None, limit: int = 5)` 调 `match_recipes` 并返回 `model_dump()` 列表；docstring 写明“只返回摘要”。`get_recipe(recipe_id: str)` 找不到时返回 `{"error": "..."}`。`format_tool_trace` 只保留工具名、参数和结果前 200 字符。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_tools.py -v`
Expected: 4 passed

- [ ] **Step 5: 接入 Agent 与 `--debug`**

`main` 用 `build_tools(recipes)`，`agent_responder` 传入 `debug=args.debug`；`SYSTEM_PROMPT` 增加三条：只推荐工具返回的菜谱；缺信息先问一个问题；把“已有/还缺”分开说。

- [ ] **Step 6: 真实 API 验收**

Run: `python -m fridgechef.chat --debug --once "我有鸡蛋、西红柿、白菜，晚上想快点吃"`
Expected: 打印 `[tool call] find_recipes(...)`，回答推荐 2–3 道菜并列出缺料。

Run: `python -m fridgechef.chat --debug --once "我有鸡蛋和西红柿，10 分钟内能做什么？"`
Expected: 调用工具；对时长未知的菜说明“时长未知”，不编造时间。

- [ ] **Step 7: 提交**

```bash
git add fridgechef/tools.py fridgechef/agent.py fridgechef/chat.py fridgechef/prompts.py tests/test_tools.py
git commit -m "feat: add recipe tools to agent"
```

**Acceptance:** 测试全绿；`--debug` 可见 `find_recipes` 调用；回答包含缺料。

---

### Task 10: 金标准验收、README 与 v1 收尾

**Learning:**
- 目标：把“看起来能用”变成“可重复验收”；记录自己的理解与坑。
- 阅读：菜鸟教程“错误处理”（选读）。
- Review：哪些查询是确定性可断言的？哪些只能人工看？

**Files:**
- Create: `tests/eval_queries.yaml`、`scripts/eval_v1.py`、`docs/learning-notes/stage-0.md` … `stage-3.md`
- Modify: `README.md`

**Interfaces:**
- Produces: `python scripts/eval_v1.py` 可重复跑的三条金标准查询。

- [ ] **Step 1: 写金标准查询**

```yaml
# tests/eval_queries.yaml
- id: q1
  question: "我有鸡蛋、西红柿、白菜，晚上想快点吃"
  expect_tool: find_recipes
  expect_any_recipe_names: ["西红柿炒鸡蛋", "包菜炒鸡蛋粉丝", "手撕包菜"]
- id: q2
  question: "我不吃辣，推荐个豆腐菜"
  expect_tool: find_recipes
  forbid_answer_text: ["麻婆豆腐"]
- id: q3
  question: "我有鸡蛋和西红柿，10 分钟内能做什么？"
  expect_tool: find_recipes
  expect_answer_contains_any: ["时长未知", "分钟"]
```

- [ ] **Step 2: 写验收脚本**

`scripts/eval_v1.py`：加载 `.env`、配置、菜谱、工具与 checkpointer；每个查询用独立 `thread_id`（如 `eval-q1`）；断言：至少调用一次 `expect_tool`；`forbid_answer_text` 不出现；`expect_any_recipe_names` 至少命中一个；回答非空。失败打印查询、工具轨迹与回答，退出码 1。

- [ ] **Step 3: 运行验收**

Run: `python -m scripts.eval_v1`
Expected: 3/3 passed。若 q1 的期望菜名不在数据里，先查 `data/recipes.json` 再调整 YAML，不要改断言来掩盖问题。

- [ ] **Step 4: 补 README 与学习笔记**

README 写：安装、`.env`、`check_env`、`chat` 命令、`eval_v1`、数据来源与许可、已知限制（时长未知、数量不换算、金额不算）。每个阶段笔记写 3–5 行：学到了什么、卡在哪、下次怎么避免。

- [ ] **Step 5: 提交**

```bash
git add tests/eval_queries.yaml scripts/eval_v1.py README.md docs/learning-notes
git commit -m "test: add v1 golden eval and docs"
```

**Acceptance:** `pytest -q` 全绿；`python -m scripts.eval_v1` 3/3 通过；README 能按步骤复现。

---

## Self-Review

- **Spec coverage:** 阶段 0（Task 1–2）、阶段 1（Task 3）、阶段 2（Task 4）、阶段 3（Task 5–10）均有对应任务；设计文档 §7.5 的边界（不算金额、数量不换算、口味按食材、替代不建表）体现在 Task 8/9 的规则里。
- **Type consistency:** `Config`、`Recipe`、`Ingredient`、`MatchResult`、`thread_config`、`build_agent`、`build_tools`、`format_tool_trace`、`agent_responder` 在各任务中名称与签名一致。
- **Review Focus tests:** 五条都指向具体测试或验收（Task 7、8、9、4、10）。
- **Out of scope:** 第 4 阶段 RAG、第 5 阶段显式 LangGraph、第 6 阶段 Web 另写计划；本计划不引入 Chroma、FastAPI、embedding。
