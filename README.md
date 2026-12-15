# FridgeChef（冰箱菜谱助手）

输入冰箱现有食材，推荐能做的菜并列出缺料。v1 为命令行版本；RAG、Web 在后续阶段加入。

## v1 已实现

- DeepSeek 接入（OpenAI 兼容接口）
- FridgeChef 人设、流式输出
- SQLite 会话记忆（同一 `thread_id` 跨重启保留）
- 374 条 HowToCook 菜谱的结构化匹配
- 工具调用：`find_recipes` / `get_recipe`
- `--debug` 打印工具调用轨迹

## 快速开始

需要 Python ≥3.11（本项目使用本机 uv 提供的 Python 3.12.14）。

```powershell
& "C:\Users\26960\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # 填入 DEEPSEEK_API_KEY / DEEPSEEK_MODEL
python -m scripts.check_env
python -m fridgechef.chat --once "你好"
```

## 数据准备

菜谱数据不提交到 git；首次使用或需要重新生成时：

```powershell
python -m scripts.fetch_howtocook   # 下载到 data/raw/HowToCook（gitignore）
python -m scripts.build_recipes     # 生成 data/recipes.json 与 data/parse_report.json
```

## 常用命令

```powershell
# 单次问答
python -m fridgechef.chat --once "两个人，我有鸡蛋、西红柿，10分钟内能做什么？"

# 调试工具调用
python -m fridgechef.chat --debug --once "一个人，15分钟内，我有猪肉，能做啥？"

# 交互模式（默认 thread=local）
python -m fridgechef.chat

# 指定会话
python -m fridgechef.chat --thread demo
```

## 测试

```powershell
python -m pytest -q
```

## 金标准验收

```powershell
python -m scripts.eval_v1
```

三条固定查询覆盖：多食材推荐、忌口排除、单食材相关性。

## 目录

- `fridgechef/`：应用代码（config、llm、chat、agent、memory、recipes、matching、tools）
- `scripts/`：环境检查、数据下载/解析、金标准验收
- `data/`：菜谱数据与本地数据库（`data/raw/`、`data/chroma/`、`*.db*` 不提交）
- `docs/`：设计文档、实施计划、学习笔记

## 数据来源

菜谱来自 [HowToCook](https://github.com/Anduin2017/HowToCook)，Unlicense（公共领域）。

## 已知限制（v1）

- 菜谱缺失的时长/难度保存为 `null`，不编造。
- 份量是文本，不做数值换算；采购清单按食材名合并。
- 不做金额计算、替代食材表、精确营养计算。
- 还没有 RAG、显式 LangGraph、Web/部署、拍照/语音。
- 单食材查询只做“是否用到该食材”的过滤；“辣椒为主料”这类语义问题留给 RAG。
