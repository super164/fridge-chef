# FridgeChef（冰箱菜谱助手）设计文档

- 日期：2026-12-08
- 状态：待用户最终审批（builder check 已完成，意见已并入 7.5 与 11）
- 项目根目录：`E:\Python_code\fridge-chef`（可改名，目录名不参与产品命名）
- 学习目标：以做代学，从零掌握 LangChain 1.x 的模型接入、记忆、工具调用、RAG、LangGraph 与 Web 部署
- 产品目标：输入冰箱现有食材，推荐能做的菜、列出缺料；逐步成长为家人可在手机上使用的日常小工具

---

## 1. 意图与背景

用户通过看文档和视频学习 LangChain，出现"看一遍觉得会了，动手还是懵"的问题。本项目通过一个真实、可用的产品，把学习拆成可验收的阶段，每个阶段由用户亲手写核心代码，Claude 负责讲解、review、给最小提示和排错。

成功的样子：

1. 用户能独立解释并修改每一层：模型接入、提示词、记忆、工具、检索、Agent 图、Web 接口。
2. 第 3 阶段结束时，命令行里能演示一个真正有用的 v1：输入食材 → 推荐菜 + 缺料。
3. 最终家人能在手机浏览器上使用，且用户知道如何控制成本与访问。
4. 每阶段都留下可运行代码、验收脚本和几行学习笔记。

反目标（即使"能跑"也算失败）：

- 用户只是复制了 Claude 写的代码，说不清为什么这样写。
- v1 贪多：同时上多模态、精确营养、多用户、公网部署，导致每个都是半成品。
- 编造营养、医疗或"保证好吃"的结论。
- 为了炫技引入不必要的框架或多 Agent。

用户与场景：

- v1 用户：学习者本人，命令行。
- 最终用户：家人/朋友，手机浏览器，零学习成本。
- 核心场景：
  1. 站在冰箱前："我有鸡蛋、西红柿、半棵白菜，晚上想快点吃。"
  2. 口味与忌口："我不吃香菜/太酸的不行。"
  3. 语义问题："不酸的白菜做法""没有料酒用什么代替？"
  4. 规划："安排三天晚餐，两个人，避开香菜。"（预算作为软约束，等有可靠价格来源后再做）
  5. 分享："把链接发给爸妈，他们打开就能用。"

---

## 2. 目标与非目标

### 2.1 本阶段（v1，第 0–3 阶段）目标

- 命令行多轮对话，接入 DeepSeek。
- 会话记忆：同一 `thread_id` 重启后仍记得上下文与偏好。
- 结构化菜谱库与匹配工具：推荐 2–3 道菜，说明缺料、时长、难度。
- 工具调用链路可见（`--debug` 打印工具名与参数）。
- 每个阶段有明确的验收命令和演示话术。

### 2.2 后续阶段目标（第 4–6 阶段）

- RAG：语义查询与替代食材建议。
- 显式 LangGraph：把 `create_agent` 的黑盒拆开，支持多步规划与采购清单。
- Web + 部署：FastAPI、手机可用、简单访问控制与成本上限。

### 2.3 非目标

- 拍照识别食材、语音输入（第 7 阶段选做）。
- 精确卡路里/营养计算（只做"荤素/蔬菜/蛋白"等启发式标签，且注明非医学建议）。
- 公网多租户 SaaS、账号体系、支付。
- 自动下单、外卖平台集成。
- 抓取有版权的菜谱网站；只使用明确许可的数据。
- 在掌握基础前引入多 Agent 编排。

---

## 3. 约束

- 操作系统：Windows 11；Python 3.12.14（uv 提供的 CPython）。LangChain 1.5 / langchain-openai 1.8 要求 Python ≥3.11，原计划的 3.10.11 不兼容，已改用 3.12。
- 项目使用自己的 `.venv`（Python 3.12.14）；`E:\Python_code\.venv` 未使用。
- 大模型：DeepSeek，OpenAI 兼容接口，`base_url = https://api.deepseek.com`。
- **DeepSeek 不提供 embedding 接口**；RAG 阶段需另选本地或第三方 embedding。
- 已验证的当前版本（2026-12-08，PyPI）：
  - `langchain 1.5.2`
  - `langgraph 1.2.25`
  - `langchain-openai 1.8.8`
  - `langchain-chroma 1.2.0`
  - `chromadb 1.5.9`
- LangChain v1 现状（学习资料必须按此校正）：
  - 新应用主推 `langchain.agents.create_agent`（底层 LangGraph）。
  - 旧 chain/agent 类（`LLMChain`、`ConversationChain`、`RetrievalQA`、`AgentExecutor`）移入 `langchain-classic`，新代码不使用。
  - LCEL 的 `|` 管道仍在 `langchain-core`，但只作为"简单直线流程"的组合工具，不再是主推的应用范式。
- 菜谱数据：HowToCook（`Anduin2017/HowToCook`），Unlicense（公共领域）；需保留来源署名。
- 网络：PyPI、HuggingFace、ModelScope 的访问速度不稳定；下载依赖与模型时允许使用镜像，并在文档中记录。
- 单人学习项目 + Claude 作为 reviewer；无团队、无 CI 要求（可后续补）。
- 预算：DeepSeek 按量计费；共享给家人前必须设置调用上限。

---

## 4. 方案选择（已定）

### 4.1 框架路线：阶段式（B）

```
裸模型调用 → 最小 LCEL 管道 → create_agent → 显式 LangGraph
```

- 第 0 阶段不用框架抽象，直接 `ChatDeepSeek.invoke(messages)`，看清"模型就是输入消息、输出消息"。
- 第 1 阶段引入 `prompt | model | parser`，只花约 20 分钟，理解 Runnable 与流式输出。
- 第 2 阶段直接使用 `create_agent` + checkpointer，获得"模型 + 工具 + 记忆"的 harness。
- 第 5 阶段用 `StateGraph` 手动搭出 agent/tools 节点与条件边，理解 `create_agent` 帮我们做了什么。

放弃的方案：

- 全程高层 API：写起来最快，但 agent 的循环、状态、工具路由全被隐藏，学习价值低。
- 第一天就显式 LangGraph：概念叠加太多（状态、边、检查点、模型接入同时学），容易卡在胶水代码上。
- 旧版 `AgentExecutor`/`LLMChain` 路线：LangChain v1 已不推荐，资料也已过时。

### 4.2 菜谱匹配：混合式（C）

```
v1：结构化过滤（确定性）       第 4 阶段：RAG（语义）作为第二个工具
```

- 结构化过滤负责"集合问题"：我有什么、缺什么、多久、几人份。
- RAG 负责"语义问题"：不酸、快手、暖胃、替代食材、做法问答。
- 两者都做成 Agent 的工具，由模型决定调用哪个，不手写路由。

放弃的方案：

- 纯向量 RAG：向量相似度不做集合运算，容易推荐"语义相近但你缺主料"的菜，例如"番茄牛腩"。
- 纯结构化：无法处理"不酸的白菜做法""适合感冒喝的汤"这类没有明确食材集合的查询。

### 4.3 学习资料

- 主读物：菜鸟教程 LangChain 教程（`https://www.runoob.com/langchain/langchain-tutorial.html`）。已核实其内容面向 v1：包含 `create_agent`、`AgentState`、middleware、checkpointer、Store、human-in-the-loop、多 Agent、RAG，且 DeepSeek 章节使用 `ChatDeepSeek`。
- 权威校正：官方文档（`docs.langchain.com`）与已安装包的实际行为。菜鸟教程不锁版本，示例中的模型名（如 `deepseek-v4-flash`）和 API 细节必须实测；不一致时以官方文档和运行结果为准。
- 补充：菜鸟教程没有显式讲 LangGraph 的 `StateGraph`，第 5 阶段以官方 LangGraph 文档为主。
- 菜鸟教程的项目章节（客服机器人、知识库问答、个人助理）只作结构参考，不作为本项目主线；用户此前看到的 `langchain-customer-service` 目录很可能来自这些章节。

---

## 5. 阶段计划与验收

| 阶段 | 构建内容 | 验收（可演示） | 主要阅读 |
|---|---|---|---|
| 0 | 环境 + DeepSeek 连通 + 裸对话 CLI | `python -m fridgechef.chat --once "你好"` 有回复；`--probe` 验证模型名与工具调用 | 菜鸟：环境搭建、DeepSeek、模型调用、消息类型 |
| 1 | 系统人设 + 最小 LCEL + 流式输出 | 问"你是谁"回答像菜谱助手；`--stream` 逐字输出 | 菜鸟：提示词、系统提示词、流式输出 |
| 2 | 记忆：`create_agent` + checkpointer + `thread_id` | 说"我不吃香菜"，下一轮记得；重启后同 thread 仍记得 | 菜鸟：对话记忆 Checkpointer、错误处理 |
| 3 | 菜谱数据清洗 + `find_recipes`/`get_recipe` + Agent | **v1 完成**：三种金标准查询通过；`--debug` 可见工具调用 | 菜鸟：@tool、工具高级特性、create_agent、Agent 工作流程 |
| 4 | RAG：embedding + Chroma + `search_recipes` 工具 | "不酸的白菜做法"返回不酸的菜；"没有料酒"给经验建议并标注非菜谱原文 | 菜鸟：RAG 概述、文档加载与分割、RAG Agent |
| 5 | 显式 LangGraph + 采购清单 + 多步规划 | "安排三天晚餐，2 人，避开香菜" 出计划与清单，可改一天 | 官方 LangGraph 文档；菜鸟：AgentState、人工介入（选读） |
| 6 | FastAPI + 手机聊天页 + 部署与限流 | 同一 Wi-Fi 下手机打开、连续对话、记忆生效 | 菜鸟：流式输出、错误处理、LangSmith（选读）；FastAPI 文档 |
| 7（选做） | 拍照识食材 / 语音 / 营养标签 / 多用户 | 按需定义 | 多模态、ASR 文档 |

### 阶段 0：连通与裸对话

- 文件：`fridgechef/config.py`、`fridgechef/chat.py`、`.env.example`、`scripts/check_env.py`。
- 用 `ChatDeepSeek`（菜鸟教程路径）或等价的 `ChatOpenAI(base_url=...)`；两者在开发时实测二选一，切换是一行。
- `--probe` 做三件事：列出可用模型（若接口支持）、普通对话、绑定一个假工具并确认返回 `tool_calls`。
- 记录实际可用的模型名到 `.env`；不要硬编码猜测的模型名。
- 验收：无 Key 时给出清晰报错；有 Key 时能连续对话两轮。

### 阶段 1：人设与最小管道

- 系统提示词约束：先问人数/时间/忌口；推荐 2–3 道；说明缺料；不编造菜谱；回答简短。
- LCEL 仅用于 `prompt | model | parser`；不引入旧 chain 类。
- 验收：同一问题的回答符合人设；`--stream` 可用。
- 学习点：Runnable 接口、提示词模板、消息角色。

### 阶段 2：记忆

- `create_agent(model, tools=[], system_prompt=..., checkpointer=...)`。
- 先用 `InMemorySaver` 跑通，再换 `SqliteSaver`（`langgraph-checkpoint-sqlite`）实现重启不丢。
- `thread_id` 规则：CLI 默认 `local`；支持 `--thread <name>` 做多会话演示。
- 偏好（忌口、人数）优先依赖对话记忆；跨会话长期偏好可先用一张 SQLite `profiles` 表，第 5 阶段再评估 LangGraph `Store`。
- 验收：两轮记忆 + 重启记忆 + 不同 thread 隔离。

### 阶段 3：结构化菜谱（v1 完成）

- 数据脚本：`scripts/build_recipes.py`，把 HowToCook Markdown 解析为 `data/recipes.json`。
- 工具：
  - `find_recipes(have, max_minutes=None, avoid=None, limit=5)` → 候选、缺料、覆盖率、时长、难度。
  - `get_recipe(recipe_id)` → 完整步骤与提示。
- 归一化：同义词表（番茄↔西红柿、马铃薯↔土豆等）、去掉数量与修饰词、识别"半棵"等。
- 基础调料（油盐酱醋糖、葱姜蒜）默认视为常备，可在配置中修改；仍报告菜谱需要的特殊调料。
- 输出限制：`find_recipes` 只返回摘要，避免把整本菜谱塞进上下文；完整步骤按需 `get_recipe`。
- 验收金标准（至少）：
  1. "我有鸡蛋、西红柿、白菜" → 推荐包含西红柿炒鸡蛋与白菜类，缺料正确。
  2. "我不吃辣/不吃香菜" → 结果不含对应食材。
  3. "10 分钟内" → 超时或时长未知的菜被过滤/标注。
- 学习点：`@tool` 的 docstring 即工具说明书；工具参数 schema；工具输出如何进入消息；agent 循环。

### 阶段 4：RAG

- 索引对象：菜谱的名称、味型/技巧、步骤文本；不索引图片。
- 切分：按菜谱为单位或按步骤小块；保留 `recipe_id` 元数据，检索后能跳回完整菜谱。
- Embedding（阶段 4 开始时做 1 小时 spike，三选一）：
  1. 本地 `BAAI/bge-small-zh-v1.5`（ModelScope 下载；`sentence-transformers`/ONNX，CPU 可跑）——默认。
  2. SiliconFlow 等 OpenAI 兼容 embedding API（需额外 Key）。
  3. 阿里 DashScope `text-embedding-v4`（需阿里 Key）。
- 向量库：Chroma 持久化到 `data/chroma/`（gitignore，可重建）。
- 工具：`search_recipes(query, k=5)` 返回菜谱片段与来源；由 Agent 决定何时调用。
- 验收："不酸的白菜做法" 不返回醋溜白菜；"没有料酒用什么代替" 给出经验建议，标注"非菜谱原文"；若 HowToCook 中有相关提示，引用 `recipe_id`。
- 学习点：embedding 与生成模型是两件事；检索质量取决于切分与元数据；何时不该用 RAG。

### 阶段 5：显式 LangGraph 与规划

- 用 `StateGraph(MessagesState)` 重写第 3–4 阶段的 agent：`agent` 节点调模型，`tools` 节点执行工具，`tools_condition` 决定回路，`compile(checkpointer=...)`。
- 与 `create_agent` 版本对照：同一组金标准查询在两种实现下结果一致。
- 新增工具：`shopping_list_add/remove/list`；`plan_meals(days, people, avoid)` 先由代码生成候选，再由模型编排。
- 计划持久化：`meal_plans` / `meal_plan_items` 存 SQLite；图状态只持有当前草稿；采购清单由计划派生（重新计算），不单独手工维护。
- "只重排受影响部分" 的定义：只重新生成被修改那一天的候选，其余天保持不变；随后重算采购清单。
- 验收：三天晚餐计划 + 采购清单；用户改一天时只重排那一天，清单同步更新。
- 预算：v1 不引入价格数据，不计算金额（见 7.5）。
- 学习点：状态、节点、条件边、检查点；`create_agent` 的黑盒对应关系。

### 阶段 6：Web 与部署

- FastAPI + 纯 HTML/JS 单页（无前端构建步骤），SSE 流式输出。
- 浏览器会话 ID ↔ `thread_id`；刷新/重开保持记忆。
- 访问控制：家庭内网 `0.0.0.0:8000` 起步；如需公网，加简单口令或 allowlist。
- 成本控制：单次最大 token、每分钟请求上限、每日预算告警。
- 验收：手机同 Wi-Fi 可用；连续多轮；断网恢复；错误提示友好。
- 学习点：把 Agent 包成服务；流式；并发与线程安全；成本。

---

## 6. 数据设计

### 6.1 来源与许可

- 主来源：`Anduin2017/HowToCook`（Unlicense / 公共领域）。
- 备选：`zkeq/vibe-cook-backend` 的 dataset 分支（由 HowToCook 派生的结构化 JSON/SQLite，Unlicense）。
- README 与数据目录保留来源、许可与修改说明。
- 不抓取下厨房、豆果等版权站点。

### 6.2 清洗流程

1. 下载 HowToCook（`scripts/fetch_howtocook.py`，记录 commit/日期）。
2. 解析 Markdown：定位原料、计算、操作等章节；先抽样 5 篇确认格式，再批量处理。
3. 输出 `data/recipes.json`；解析失败或字段缺失的菜谱单独记录到 `data/parse_report.json`，人工抽查，不静默丢弃。
4. 生成后提交 `recipes.json`（保证可复现），原始仓库与图片不提交。
5. 若 Markdown 解析成本过高，切换到结构化备选数据集；切换点在第 3 阶段开始前决定。

### 6.3 `recipes.json` 结构（示意）

```json
{
  "id": "tomato-scrambled-eggs",
  "name": "西红柿炒鸡蛋",
  "category": "vegetable",
  "difficulty": "简单",
  "minutes": 15,
  "servings": 2,
  "ingredients": [
    {"name": "西红柿", "amount": "2 个", "optional": false},
    {"name": "鸡蛋", "amount": "3 个", "optional": false},
    {"name": "葱", "amount": "1 根", "optional": true}
  ],
  "steps": ["……"],
  "source": "HowToCook",
  "source_path": "dishes/..."
}
```

字段缺失规则：

- `minutes` 缺失 → 返回 `null`，UI 显示"时长未知"，不编造。
- `difficulty` 缺失 → `null`，不猜。
- `servings` 缺失 → 默认 2 人份，并在数据中标记 `servings_estimated: true`。

---

## 7. 工具与 Agent 设计

### 7.1 工具清单

| 阶段 | 工具 | 输入 | 输出 | 说明 |
|---|---|---|---|---|
| 3 | `find_recipes` | `have: list[str]`, `max_minutes: int?`, `avoid: list[str]?`, `limit: int = 5` | 候选摘要 + 缺料 + 覆盖率 + 时长/难度 | 只返回摘要，控制 token |
| 3 | `get_recipe` | `recipe_id: str` | 完整步骤、用料、提示 | 按需展开 |
| 4 | `search_recipes` | `query: str`, `k: int = 5` | 片段 + `recipe_id` + 相似度 | 语义问题 |
| 5 | `shopping_list_add` / `remove` / `list` | 食材与数量 | 当前清单 | 持久化到 SQLite |
| 5 | `plan_meals` | 天数、人数、忌口 | 候选计划 | 代码算候选，模型编排；不算金额 |

### 7.2 匹配算法（`find_recipes`）

1. 归一化：同义词、去数量、去修饰词（"半棵白菜"→"白菜"）。
2. 必需食材 = `optional=false`；基础调料视为常备。
3. `coverage = 命中的必需食材数 / 必需食材总数`。
4. `missing_required = 必需食材 - 已有`；`missing_optional` 单独列出。
5. 过滤：`avoid` 命中即排除；`max_minutes` 超时排除；`minutes=null` 在有时长限制时标注而不静默排除。
6. 排序：缺料少 → 覆盖率高 → 时间短 → 难度低。
7. 返回 top `limit`；每项包含 `recipe_id` 供 `get_recipe` 展开。

### 7.3 系统提示词原则

- 身份：FridgeChef，务实、简短、不夸张。
- 缺信息时先问一个最关键的问题（人数/时间/忌口），不要一次问五个。
- 只推荐工具返回的菜谱；不凭空发明菜名或用料。
- 明确区分"你已有的"与"还缺的"。
- 营养建议只给启发式标签，并声明不是医学建议。
- 中文回答，除非用户使用其他语言。

### 7.4 记忆与持久化

| 数据 | 存储 | 生命周期 |
|---|---|---|
| 对话状态 | LangGraph checkpointer（SQLite） | 按 `thread_id` 持久 |
| 长期偏好（忌口） | 先 SQLite `profiles` 表 | 跨 thread |
| 菜谱主数据 | `data/recipes.json` | 只读，随版本更新 |
| 向量索引 | `data/chroma/` | 可重建 |
| 采购清单 | SQLite | 按用户/家庭 |
| 餐单（第 5 阶段） | SQLite `meal_plans` / `meal_plan_items` | 按用户/家庭，由计划派生清单 |

### 7.5 数据精度与能力边界（reviewer 后补）

- **口味约束**：v1 的 `avoid` 只做食材级排除（"不吃辣" → 辣椒/花椒/豆瓣酱/辣椒油等，由同义词表覆盖）；"不酸"这类味型判断放在第 4 阶段，用语义检索解决，不新增结构化味型字段。若后续发现检索不稳定，再补 `taste_tags` 并重新清洗数据。
- **数量精度**：`amount` 保留自由文本（"2 个""半棵""适量"）；采购清单按食材名合并，数量只展示原文，不做数值换算。`plan_meals` 按人数做启发式份量提示，并标注"份量为估算"。
- **预算**：v1 不引入食材价格数据，不计算金额，也不编造价格；第 5 阶段验收不含预算。若以后要算，需先确定价格来源与日期，并标注估算属性。
- **替代食材**：v1 不建替代表。模型给出经验建议时必须标注"经验建议，非菜谱原文"；若 HowToCook 原文有相关提示，则引用 `recipe_id`。系统提示词禁止把经验建议说成菜谱原文。
- **采购清单**：由餐单派生，是只读快照（用户可手动加减，但下一次重算会以计划为准）；不追求与厨房库存实时同步。

---

## 8. 工程结构与依赖

```text
fridge-chef/
├─ .env.example
├─ .gitignore
├─ README.md
├─ requirements.txt
├─ fridgechef/
│  ├─ __init__.py
│  ├─ config.py          # 读 .env，校验必填项
│  ├─ chat.py            # 阶段 0–1 CLI
│  ├─ agent.py           # 阶段 2–3 create_agent 组装
│  ├─ graph.py           # 阶段 5 显式 LangGraph
│  ├─ recipes.py         # 数据模型、加载、归一化
│  ├─ tools.py           # find/get/search/shopping/plan
│  ├─ memory.py          # checkpointer、profiles
│  └─ web.py             # 阶段 6 FastAPI
├─ scripts/
│  ├─ fetch_howtocook.py
│  ├─ build_recipes.py
│  └─ check_env.py
├─ data/
│  ├─ recipes.json
│  ├─ parse_report.json
│  ├─ chroma/            # gitignore
│  └─ fridgechef.db      # gitignore
├─ tests/
│  ├─ test_recipes.py
│  ├─ test_tools.py
│  └─ eval_queries.yaml
├─ docs/
│  ├─ superpowers/specs/2026-12-08-fridge-chef-design.md
│  └─ learning-notes/
└─ .venv/                # gitignore
```

依赖（安装后锁定具体版本）：

- 核心：`langchain`、`langchain-deepseek`（或 `langchain-openai`）、`python-dotenv`
- 记忆：`langgraph-checkpoint-sqlite`
- RAG：`langchain-chroma`、`chromadb`、embedding 方案对应依赖
- Web：`fastapi`、`uvicorn[standard]`
- 开发：`pytest`、`ruff`

`.env.example`：

```dotenv
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=
FRIDGECHEF_DB=data/fridgechef.db
```

`.gitignore` 至少包含：`.env`、`.venv/`、`__pycache__/`、`data/chroma/`、`*.db`、`data/raw/`。

---

## 9. 验证策略

- 确定性部分用 pytest：数据解析、归一化、匹配算法、缺料计算、清单 CRUD。
- LLM 部分用金标准查询 + 人工/结构化断言：
  - 工具是否被调用（检查消息中的 `tool_calls`）。
  - 返回的 `recipe_id` 是否在期望集合内。
  - 是否出现被禁食材。
- `tests/eval_queries.yaml` 记录每阶段查询与期望性质；每阶段结束跑一遍。
- 不做 LLM-as-judge（v1 不必要，且不稳定）。
- 每阶段验收命令写入 README。

---

## 10. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| DeepSeek 模型名与菜鸟教程不一致 | 第一行代码就跑不通 | 阶段 0 `--probe` 实测；模型名进 `.env`；准备 `ChatOpenAI` 回退 |
| 所选模型工具调用不稳定 | Agent 不调工具或参数错 | 阶段 0 先验证；必要时换模型；工具参数保持简单 |
| 菜谱 Markdown 格式不统一 | 数据清洗耗时 | 先抽样 5 篇；失败记录不静默丢弃；超预算则切换结构化备选数据集 |
| 中文食材同义词/别名多 | 缺料判断错误 | 维护同义词表 + 测试用例；先覆盖常见 50 个食材 |
| embedding 下载/安装困难（torch、HF） | 第 4 阶段卡住 | 先做 1 小时 spike；默认 ModelScope + ONNX/CPU；备选 API embedding |
| 菜鸟教程版本滞后 | 代码与本地包不符 | 以官方文档与运行结果为准；每段示例先跑再讲 |
| 分享给家人产生 API 费用 | 账单失控 | Web 阶段加 token/频率上限、allowlist、每日额度 |
| 范围膨胀 | 每样半成品 | 阶段门禁：未通过验收不进入下一阶段 |

---

## 11. 学习协作方式（已选：导师模式 A）

### 11.1 代码分工

用户写（核心学习目标）：

| 文件/模块 | 内容 |
|---|---|
| `fridgechef/config.py` | 读取 .env、校验必填项、模型配置 |
| `fridgechef/chat.py` | 裸对话 CLI、消息历史、`--once`/`--stream` |
| 提示词 | 系统人设、推荐格式、追问策略 |
| `fridgechef/agent.py` | `create_agent` 组装、工具注册、checkpointer/thread_id |
| `fridgechef/tools.py` | `find_recipes`/`get_recipe`/`search_recipes`/购物清单/`plan_meals` 的核心逻辑 |
| `fridgechef/memory.py` | checkpointer 接入、profiles 表 |
| `fridgechef/graph.py` | 显式 `StateGraph`（第 5 阶段） |
| `fridgechef/web.py` | FastAPI 路由、session→thread_id、流式响应 |
| 测试断言 | 针对解析/匹配/工具的金标准断言 |

Claude 提供（非学习性脚手架，用户可改）：

| 内容 | 边界 |
|---|---|
| 项目骨架 | requirements、.gitignore、.env.example、README 模板 |
| 数据下载 | `scripts/fetch_howtocook.py` |
| 数据清洗第一版 | `scripts/build_recipes.py`，用户读懂后自己改规则 |
| 测试骨架 | pytest 配置与 1 个示例测试；断言由用户补 |
| Web 外壳 | HTML/CSS/JS 单页；用户写后端接口与会话接线 |
| 评审与排错 | review、最小提示、定位方法 |

### 11.2 节奏与规则

- 每阶段：Claude 用 10–15 分钟讲目标、关键 API、常见坑与验收标准 → 用户写 → 卡住超过约 20 分钟给最小提示 → 一起 review → 用户演示验收。
- Claude 不主动重写核心代码；用户明确要求完整答案时，Claude 给答案，但用户需在进入下一阶段前解释关键行。
- 跑通后 review：为什么这样写、哪里可简化、下一层抽象解决了什么。
- 用户写 5 行学习笔记到 `docs/learning-notes/stage-N.md`。
- 每阶段结束必须能演示，未通过不进入下一阶段。
- 所有命令、配置、坑记录在 README，方便复现。

### 11.3 计划的形态

因为实施者主要是用户，`writing-plans` 产出的计划使用"阶段关卡 + 课程式任务"：
每个阶段包含：学习目标、要读的章节、练习（用户动手）、验收命令、提示阶梯（卡住时按顺序给）、review 问题。不是"Claude 执行的任务清单"。

---

## 12. 已定决策与留给构建者的空间

已定（作者判断）：

- 项目根目录与包名：`E:\Python_code\fridge-chef` / `fridgechef`。
- 框架路线 B + 匹配路线 C。
- v1 为命令行，Web 放第 6 阶段。
- 菜谱数据以 HowToCook 为主，结构化数据集为备选。
- 结构化匹配优先于向量检索；RAG 作为第 4 阶段的第二个工具。
- `recipes.json` 提交到仓库；原始数据、向量库、数据库不提交。
- Web 用纯 HTML/JS，不引入前端构建链。
- 第 5 阶段不做金额计算；采购清单按食材名合并，数量不做数值换算。
- 口味约束 v1 只做食材级排除；"不酸"等味型靠第 4 阶段语义检索。
- 替代建议先走模型经验 + 明确标注，不建替代表。
- 餐单持久化在 SQLite，采购清单由餐单派生。
- 学习分工采用导师模式 A：用户写 LangChain 核心，Claude 提供非学习性脚手架并 review（详见 11.1）。

留给构建者（实现时决定）：

- `ChatDeepSeek` 与 `ChatOpenAI` 的最终选择（以阶段 0 实测为准）。
- 具体的 Markdown 解析规则与人工修补范围。
- 同义词表的初始规模与维护方式。
- embedding 方案三选一（第 4 阶段 spike 后定）。
- 采购清单的表结构与并发策略。
- 第 6 阶段的部署平台与访问控制实现。

---

## 附录 A：菜鸟教程章节映射

| 阶段 | 菜鸟教程章节 |
|---|---|
| 0 | 环境搭建、LangChain DeepSeek、模型调用、常用参数、消息类型 |
| 1 | 提示词、系统提示词、流式输出、结构化输出（选读） |
| 2 | 对话记忆 Checkpointer、Store（选读）、错误处理 |
| 3 | @tool、工具高级特性、create_agent()、Agent 工作流程、AgentState |
| 4 | RAG 概述、文档加载与分割、RAG Agent |
| 5 | AgentState；人工介入、多 Agent（选读）；官方 LangGraph 文档 |
| 6 | 流式输出、错误处理、LangSmith（选读）；FastAPI 文档 |

参考项目章节（只借结构，不照抄）：

- 客服机器人：`langchain-project-customer-service.html`
- 知识库问答：`langchain-project-knowledge-qa.html`
- 多工具个人助理：`langchain-project-personal-assistant.html`

## 附录 B：当前版本的官方依据（2026-12-08）

- LangChain v1 迁移指南：`https://docs.langchain.com/oss/python/migrate/langchain-v1`
- LangChain Agents 文档：`https://docs.langchain.com/oss/python/langchain/agents`
- `langchain-classic` 参考：`https://reference.langchain.com/python/langchain-classic/langchain_classic`
- HowToCook：`https://github.com/Anduin2017/HowToCook`（Unlicense）
- 结构化备选数据集：`https://github.com/zkeq/vibe-cook-backend/tree/dataset`（Unlicense）
