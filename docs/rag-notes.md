# RAG / Embedding 记录

- 状态：已验证（2026-12-14）
- Backend：openai_compatible
- Base URL：https://maas.qianwenaiapi.com/compatible-mode/v1
- Model：qwen3.7-text-embedding-flash
- Dimension：1024
- 构建日期：2026-12-14
- 查询样本：“不酸的白菜做法” → dimension 1024，latency 0.37s

## 备注

- `https://maas.qianwenaiapi.com/compatible-mode/v1` 和 `https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1` 都可用；`/api/v1` 不是 OpenAI 兼容的 embedding 路径，会 404。
- `qianwenaiapi.com` 的 MaaS 原生 embedding 接口路径是 `/api/v1/services/embeddings/text-embedding/text-embedding`，但 payload 是 DashScope 格式，当前 `OpenAIEmbeddings` 不适用。
- `qwen3-vl-embedding` 不在 DashScope compatible 模式的支持列表里；`qwen3.7-text-embedding-flash` 和 `text-embedding-v4` 可用。
- 换 embedding 模型必须重建 `data/chroma/`，不同模型的向量空间不能混用。
- API key 已在聊天中暴露过，建议测试后轮换。
