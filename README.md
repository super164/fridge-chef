# FridgeChef（冰箱菜谱助手）

输入冰箱现有食材，推荐能做的菜并列出缺料。v1 为命令行版本；RAG、Web 在后续阶段加入。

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

## 目录

- `fridgechef/`：应用代码
- `scripts/`：环境检查、数据下载与清洗
- `data/`：菜谱数据与本地数据库（数据库与原始数据不提交）
- `docs/`：设计文档、实施计划、学习笔记

## 数据来源

菜谱来自 [HowToCook](https://github.com/Anduin2017/HowToCook)，Unlicense（公共领域）。

## 已知限制（v1）

- 菜谱缺失的时长/难度保存为 `null`，不编造。
- 采购清单按食材名合并，数量不换算。
- 不做金额计算、替代食材表、RAG、Web。
