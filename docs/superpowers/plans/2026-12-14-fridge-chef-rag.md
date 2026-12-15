# FridgeChef RAG（阶段 4）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Execution mode for this project:** 导师模式 A（见设计文档 §11）。用户写核心代码；Claude 提供标 `[脚手架]` 的任务、讲解与 review。不要用 subagent 代替用户完成核心任务。

**Goal:** 给 FridgeChef 增加语义检索工具，让它能回答“不酸的白菜”“暖胃的汤”“没有料酒用什么代替”这类没有明确食材集合的问题，同时保留 v1 的结构化匹配。

**Architecture:** 把每条菜谱转成一个 LangChain `Document`（名称 + 食材 + 步骤 + 提示），用**可配置的** embedding（默认 OpenAI 兼容第三方接口，可选本地模型）写入 Chroma；新增 `search_recipes` 工具，由 agent 在“语义/口味/做法”类问题上调用；“我有什么→能做什么/缺什么”仍走 `find_recipes`。

**Tech Stack:** Python 3.12.14、LangChain 1.5.2、`langchain-chroma`、`chromadb`、可配置 embedding（OpenAI 兼容第三方接口，如 SiliconFlow/DashScope；可选本地 `BAAI/bge-small-zh-v1.5`）。

**Spec:** `docs/superpowers/specs/2026-12-08-fridge-chef-design.md`（§4.2 混合匹配、§5 阶段 4）

## Global Constraints

- 保持 v1 稳定：现有 **56 个测试**和 **3/3 金标准验收**必须继续通过。
- DeepSeek 只提供对话接口，**不提供 embedding**；embedding provider 必须可配置，不硬编码厂商。
- embedding 配置项：`EMBEDDING_BACKEND`（`openai_compatible` / `local`）、`EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_MODEL`。
- 中文查询必须用中文 embedding；不要让英文 `all-MiniLM` 之类的默认模型凑合。
- 换 embedding 模型必须重建索引；索引目录记录模型签名，模型不匹配时提示重建。
- 暂无第三方 key 时，单元测试用 `FakeEmbeddings`；真实索引和 q4/q5 验收在 key 配好后补。
- 一条菜谱一个 Document；必须带 `recipe_id` 元数据，搜索结果能回到 `get_recipe`。
- 向量索引写到 `data/chroma/`，不提交；`recipes.json` 变化后要能重建。
- 不在本计划里做 Web、显式 LangGraph、多用户、拍照/语音。
- API key 只从 `.env` 读，不提交；本地模型下载要记录来源/日期。
- Windows + Python 3.12.14；所有文件读写显式 `encoding="utf-8"`。

## Review Focus

1. **embedding 后端不可用**（本地模型装不上/下载失败/API 没 key）→ 索引根本建不起来。Task 0 的 spike 必须给出可用后端，并在 `docs/rag-notes.md` 记录。
2. **语义检索返回错误菜谱**（例如“不酸的白菜”返回醋溜白菜）→ Task 5 的 q4 金标准必须覆盖，必要时加 metadata 过滤或重排。
3. **索引过期/重复**（改了 `recipes.json` 但 Chroma 还是旧的）→ Task 2 的 `reset=True` 重建和文档数量测试。
4. **路由错误**（“我有猪肉”走 `search_recipes`，或“不酸”走 `find_recipes`）→ Task 4 的提示词 + Task 5 的 q1–q5 金标准。
5. **搜索结果与 `recipe_id` 对不上**（模型编造 id / `get_recipe` 找不到）→ Task 3 的元数据测试 + q4 答案检查。

---

## Task 0: Embedding 配置与连通性检查 `[脚手架 + 用户运行]`

> **配置优先：** 不要求本地模型。优先用第三方 OpenAI 兼容接口；把 `EMBEDDING_BACKEND=openai_compatible`、`EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_MODEL` 写进 `.env` 即可。本地 BGE 只是可选 fallback；如果直接用第三方接口，Step 1 的本地依赖可以跳过。

**Files:**
- Create: `scripts/spike_embeddings.py`（可丢弃的验证脚本）
- Create: `docs/rag-notes.md`

**Interfaces:**
- Produces: `docs/rag-notes.md` 中的决定：`EMBEDDING_BACKEND`（`local` / `siliconflow`）、模型名、维度、构建耗时。

- [ ] **Step 1: 安装本地 embedding 依赖**

```powershell
cd E:\Python_code\fridge-chef
.\.venv\Scripts\Activate.ps1
pip install -U langchain-chroma chromadb langchain-huggingface sentence-transformers
```

如果 torch 下载太慢，先单独装 CPU 版：

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

- [ ] **Step 2: 写 spike 脚本**

脚本读 `data/recipes.json` 的前 20 条，用 `HuggingFaceEmbeddings(model_name="BAAI/bge-small-zh-v1.5")` 生成向量，对以下查询打印 top 3 菜名和分数：

```python
QUERIES = ["不酸的白菜做法", "暖胃的汤", "快手鸡蛋", "没有料酒的替代"]
```

若 HuggingFace 下载失败，设置 `HF_ENDPOINT=https://hf-mirror.com`；仍失败则从 ModelScope 下载模型。

- [ ] **Step 3: 第三方接口（推荐路径，可配置）**

如果不想装本地模型，或本地 30 分钟内装不上/下载失败，直接用任意 OpenAI 兼容 embedding 接口：

```dotenv
EMBEDDING_BACKEND=openai_compatible
EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
EMBEDDING_API_KEY=...
EMBEDDING_MODEL=BAAI/bge-m3
```

用 `OpenAIEmbeddings(base_url=EMBEDDING_BASE_URL, api_key=EMBEDDING_API_KEY, model=EMBEDDING_MODEL)` 跑同样的查询。换厂商只改这三项，不改代码。

- [ ] **Step 4: 记录决定**

在 `docs/rag-notes.md` 写下：

- 选中的 backend 与模型名
- 向量维度
- 构建 20 条/全量 374 条的耗时
- “不酸的白菜做法” top 3 结果（要出现白菜类菜谱，而不是只有醋溜白菜）

**Acceptance:** `docs/rag-notes.md` 有明确后端；至少一条查询返回语义相关结果；v1 的 56 个测试仍然通过。

---

## Task 1: RAG 依赖、`get_embeddings` 与菜谱文档

**Files:**
- Create: `requirements-rag.txt`
- Create: `fridgechef/rag.py`
- Create: `tests/test_rag.py`
- Modify: `.env.example`

**Interfaces:**
- Produces:
  - `CHROMA_DIR: Path`（`PROJECT_ROOT / "data" / "chroma"`）
  - `COLLECTION_NAME = "fridgechef_recipes"`
  - `get_embeddings() -> Embeddings`
  - `recipe_documents(recipes: list[Recipe]) -> list[Document]`

- [ ] **Step 1: 写失败的文档构建测试**

```python
# tests/test_rag.py
from fridgechef.rag import recipe_documents
from fridgechef.recipes import Ingredient, Recipe

RECIPES = [
    Recipe(
        id="vegetable_dish/西红柿炒鸡蛋",
        name="西红柿炒鸡蛋",
        category="vegetable_dish",
        ingredients=[Ingredient(name="西红柿"), Ingredient(name="鸡蛋")],
        steps=["打蛋", "翻炒"],
        minutes=15,
        difficulty="简单",
        tips=["可以加糖"],
    )
]

def test_recipe_documents_one_per_recipe():
    docs = recipe_documents(RECIPES)
    assert len(docs) == 1
    assert docs[0].metadata["recipe_id"] == RECIPES[0].id
    assert docs[0].metadata["name"] == "西红柿炒鸡蛋"
    assert "西红柿" in docs[0].page_content
    assert "打蛋" in docs[0].page_content
    assert "可以加糖" in docs[0].page_content
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_rag.py -v`
Expected: FAIL（`ModuleNotFoundError` 或 `ImportError`）

- [ ] **Step 3: 实现 `fridgechef/rag.py`**

- `PROJECT_ROOT = Path(__file__).resolve().parents[1]`
- `CHROMA_DIR = PROJECT_ROOT / "data" / "chroma"`
- `get_embeddings()`：读 `EMBEDDING_BACKEND`（默认 `openai_compatible`）、`EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_MODEL`；`openai_compatible` 返回 `OpenAIEmbeddings(base_url=..., api_key=..., model=...)`，`local` 返回 `HuggingFaceEmbeddings`。缺配置时抛 `EmbeddingConfigError`。
- `recipe_documents`：一条菜谱一个 `Document`；`page_content` 含名称、类别、时长/难度、食材、步骤、提示；`metadata={"recipe_id":..., "name":..., "category":...}`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_rag.py -v`
Expected: PASS

- [ ] **Step 5: 记录依赖**

`requirements-rag.txt` 写入本次实际安装的 `langchain-chroma`、`chromadb`、`langchain-huggingface`、`sentence-transformers` 版本；`.env.example` 增加：

```dotenv
EMBEDDING_BACKEND=openai_compatible
EMBEDDING_BASE_URL=
EMBEDDING_API_KEY=
EMBEDDING_MODEL=
# 或者本地：
# EMBEDDING_BACKEND=local
# EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5
```

- [ ] **Step 6: 提交**

```bash
git add fridgechef/rag.py tests/test_rag.py requirements-rag.txt .env.example
git commit -m "feat: add recipe documents and embedding config"
```

**Acceptance:** `pytest tests/test_rag.py -v` 通过；`python -c "from fridgechef.rag import get_embeddings; print(type(get_embeddings()))"` 能返回一个 `Embeddings` 对象（会加载模型）。

---

## Task 2: Chroma 构建/加载与索引脚本

**Files:**
- Modify: `fridgechef/rag.py`
- Create: `scripts/build_chroma.py`
- Modify: `tests/test_rag.py`

**Interfaces:**
- Produces:
  - `build_vectorstore(recipes: list[Recipe], persist_dir: Path = CHROMA_DIR, embeddings=None, reset: bool = False) -> Chroma`
  - `load_vectorstore(persist_dir: Path = CHROMA_DIR, embeddings=None) -> Chroma | None`
  - `format_search_results(results: list[tuple[Document, float]]) -> list[dict]`

- [ ] **Step 1: 写失败的向量库测试**

用一个确定性的 `FakeEmbeddings`（`embed_documents` 返回固定二维向量，`embed_query` 返回固定向量），在 `tmp_path` 上：

- `build_vectorstore(RECIPES, persist_dir=tmp_path, embeddings=fake)` 后能 `similarity_search_with_score`
- 重新 `load_vectorstore(tmp_path, fake)` 后仍能查到
- `format_search_results` 返回的 dict 含 `recipe_id`、`name`、`snippet`、`score`

```python
from langchain_core.embeddings import Embeddings

class FakeEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [[1.0, float(i)] for i, _ in enumerate(texts)]
    def embed_query(self, text):
        return [1.0, 0.0]
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_rag.py -v`
Expected: FAIL（函数不存在）

- [ ] **Step 3: 实现构建/加载**

- `build_vectorstore`：`reset=True` 时删除 `persist_dir`；用 `Chroma.from_documents(..., collection_name=COLLECTION_NAME, persist_directory=str(persist_dir))`。
- `load_vectorstore`：目录不存在返回 `None`；否则返回 `Chroma(persist_directory=..., collection_name=..., embedding_function=...)`。
- `format_search_results`：`Document` + score → `{"recipe_id", "name", "snippet", "score"}`；`snippet = page_content[:300]`。
- `build_vectorstore` 在 `persist_dir` 写 `EMBEDDING.txt`（backend/model/dimension/date）；`load_vectorstore` 发现模型名与当前配置不一致时打印警告并提示重建索引。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_rag.py -v`
Expected: PASS

- [ ] **Step 5: 写索引脚本并跑全量**

`scripts/build_chroma.py`：加载 `data/recipes.json`，`build_vectorstore(recipes, reset=True)`，打印条数与耗时。运行：

```powershell
python -m scripts.build_chroma
```

Expected: `data/chroma/` 生成；用真实 embedding 查询“不酸的白菜做法”能返回结果。

- [ ] **Step 6: 提交**

```bash
git add fridgechef/rag.py scripts/build_chroma.py tests/test_rag.py requirements-rag.txt
git commit -m "feat: build and load recipe vector store"
```

**Acceptance:** 单元测试通过；全量 374 条能建索引；`data/chroma/` 未被 git 跟踪。

---

## Task 3: `search_recipes` 工具

**Files:**
- Modify: `fridgechef/tools.py`
- Modify: `tests/test_tools.py`
- Modify: `tests/test_rag.py`（或用 `tests/test_tools.py`）

**Interfaces:**
- Produces:
  - `build_tools(recipes: list[Recipe], vectorstore=None) -> list[BaseTool]`
  - 有 vectorstore 时工具名固定为 `["find_recipes", "get_recipe", "search_recipes"]`
  - `search_recipes(query: str, k: int = 5) -> list[dict]`

- [ ] **Step 1: 写失败的工具测试**

```python
class FakeVectorStore:
    def similarity_search_with_score(self, query, k=5):
        from langchain_core.documents import Document
        return [
            (Document(page_content="白菜做法", metadata={"recipe_id": "r1", "name": "白菜"}), 0.1)
        ]

def test_build_tools_with_vectorstore_exposes_search():
    tools = build_tools(RECIPES, vectorstore=FakeVectorStore())
    assert [t.name for t in tools] == ["find_recipes", "get_recipe", "search_recipes"]

def test_search_recipes_returns_metadata():
    search = build_tools(RECIPES, vectorstore=FakeVectorStore())[2]
    result = search.invoke({"query": "不酸的白菜"})
    assert result[0]["recipe_id"] == "r1"
    assert result[0]["name"] == "白菜"
```

- [ ] **Step 2: 运行并确认失败**

Run: `pytest tests/test_tools.py -v`
Expected: FAIL（`build_tools` 不接受 `vectorstore` 或没有第三个工具）

- [ ] **Step 3: 实现 `build_tools(recipes, vectorstore=None)`**

- 保留 `find_recipes`、`get_recipe`。
- `vectorstore` 非空时，追加 `@tool search_recipes(query: str, k: int = 5)`：
  - `k = max(1, min(k, 10))`
  - `vectorstore.similarity_search_with_score(query, k=k)`
  - `format_search_results(...)`
  - docstring 写明：语义/口味/做法/替代查询；返回 `recipe_id/name/snippet/score`；完整步骤用 `get_recipe`。

- [ ] **Step 4: 运行并确认通过**

Run: `pytest tests/test_tools.py -v`
Expected: PASS（原有两条工具测试也仍通过）

- [ ] **Step 5: 提交**

```bash
git add fridgechef/tools.py tests/test_tools.py
git commit -m "feat: add semantic recipe search tool"
```

**Acceptance:** 无 vectorstore 时两个工具；有 vectorstore 时三个工具；`search_recipes.invoke` 返回带元数据的列表。

---

## Task 4: 接入 agent 与提示词路由

**Files:**
- Modify: `fridgechef/chat.py`
- Modify: `fridgechef/prompts.py`
- Modify: `tests/test_prompts.py`

**Interfaces:**
- Consumes: `load_vectorstore`、`build_tools(..., vectorstore=...)`
- Produces: CLI 在存在索引时自动加载 `search_recipes`；提示词区分 `find_recipes` 与 `search_recipes`。

- [ ] **Step 1: 修改 `chat.py`**

- `from fridgechef.rag import load_vectorstore`
- `main` 里：
  ```python
  vectorstore = load_vectorstore()
  tools = build_tools(recipes, vectorstore=vectorstore)
  agent = build_agent(config, tools=tools, checkpointer=saver)
  ```
- 如果 `vectorstore is None`，往 stderr 打一条提示（不影响 `--once` 的 stdout）：先运行 `python -m scripts.build_chroma`。

- [ ] **Step 2: 更新提示词**

在 `SYSTEM_PROMPT` 追加：

- “我有什么→能做什么/缺什么/多久” → `find_recipes`
- “不酸/暖胃/快手/没有料酒/适合感冒”等口味、做法、替代 → `search_recipes`
- 搜索结果只是片段；需要完整步骤时再 `get_recipe`
- 不把 `search_recipes` 的片段说成完整菜谱

- [ ] **Step 3: 测试提示词包含路由规则**

```python
def test_system_prompt_has_rag_routing_rules():
    assert "search_recipes" in SYSTEM_PROMPT
    assert "find_recipes" in SYSTEM_PROMPT
```

- [ ] **Step 4: 运行测试**

Run: `pytest tests/test_prompts.py tests/test_chat.py tests/test_tools.py -v`
Expected: PASS

- [ ] **Step 5: 真实验收**

```powershell
python -m fridgechef.chat --debug --once "我有白菜，想做不酸的做法"
python -m fridgechef.chat --debug --once "一个人，15分钟内，我有猪肉，能做啥？"
python -m fridgechef.chat --debug --once "没有料酒用什么代替"
```

Expected:
- 第一条调用 `search_recipes`，不推荐醋溜白菜
- 第二条仍然调用 `find_recipes`，推荐猪肉菜
- 第三条走 `search_recipes` 或模型经验建议，并标注“经验建议，非菜谱原文”

- [ ] **Step 6: 提交**

```bash
git add fridgechef/chat.py fridgechef/prompts.py tests/test_prompts.py
git commit -m "feat: route semantic queries to recipe search"
```

**Acceptance:** 三条验收命令的工具选择正确；原有 v1 测试不回归。

---

## Task 5: 金标准验收、README 与 RAG 笔记

**Files:**
- Modify: `tests/eval_queries.yaml`
- Modify: `scripts/eval_v1.py`
- Modify: `README.md`
- Create: `docs/rag-notes.md`（Task 0 已建，这里补全）
- Create: `docs/learning-notes/stage-4.md`

**Interfaces:**
- Produces: 5 条金标准查询；`python -m scripts.eval_v1` 5/5。

- [ ] **Step 1: 增加两条 RAG 金标准**

```yaml
- id: q4
  question: "我有白菜，想做不酸的做法"
  expect_tool: search_recipes
  forbid_answer_text: ["醋溜白菜"]

- id: q5
  question: "适合感冒喝的汤"
  expect_tool: search_recipes
  expect_answer_contains_any: ["汤"]
```

- [ ] **Step 2: 扩展 `eval_v1.py` 的断言**

支持 `expect_answer_contains_any`：回答里至少出现一个词，否则失败。

- [ ] **Step 3: 运行 5 条验收**

```powershell
python -m scripts.eval_v1
```

Expected: `5/5 passed`。如果 q4 失败，先看检索结果，不要改断言掩盖问题。如果当前没有可用的第三方 embedding key，先用 local 或 `FakeEmbeddings` 跑代码测试，把 q4/q5 的真实验收标记为“待 key 配好后补”。

- [ ] **Step 4: 更新 README 与笔记**

- README 增加：`pip install -r requirements-rag.txt`、`python -m scripts.build_chroma`、RAG 工具路由、索引重建说明。
- `docs/rag-notes.md`：后端、模型、维度、构建日期、5 条查询的 top 3。
- `docs/learning-notes/stage-4.md`：3–5 行学习笔记（用户填写）。

- [ ] **Step 5: 提交**

```bash
git add tests/eval_queries.yaml scripts/eval_v1.py README.md docs/rag-notes.md docs/learning-notes/stage-4.md
git commit -m "docs: add RAG eval and setup notes"
```

**Acceptance:** `python -m pytest -q` 全绿；`python -m scripts.eval_v1` 5/5；README 能按步骤重建索引。

---

## Self-Review

- **Spec coverage:** 阶段 4 的索引、检索工具、混合路由、语义验收均有对应任务；没有把 LangGraph/Web 混进来。
- **Type consistency:** `get_embeddings`、`recipe_documents`、`build_vectorstore`、`load_vectorstore`、`format_search_results`、`build_tools(..., vectorstore=...)`、`search_recipes` 在任务间名称一致。
- **Review Focus tests:** 后端不可用（Task 0）、语义错误（Task 5 q4）、索引过期（Task 2）、路由错误（Task 4/5）、元数据不匹配（Task 3）。
- **Out of scope:** 显式 LangGraph、Web/部署、多用户、拍照/语音另写计划。
