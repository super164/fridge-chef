"""检查 third-party / local embedding 配置是否可用。"""

import time

from dotenv import load_dotenv

from fridgechef.rag import EmbeddingConfigError, get_embeddings


def main() -> int:
    load_dotenv()
    try:
        embeddings = get_embeddings()
    except EmbeddingConfigError as exc:
        print(f"配置错误：{exc}")
        print(
            "请在 .env 中设置 EMBEDDING_BACKEND / EMBEDDING_BASE_URL / "
            "EMBEDDING_API_KEY / EMBEDDING_MODEL"
        )
        return 2

    text = "不酸的白菜做法"
    started = time.perf_counter()
    try:
        vector = embeddings.embed_query(text)
    except Exception as exc:  # noqa: BLE001 - 打印真实错误
        print(f"调用失败：{type(exc).__name__}: {exc}")
        return 1
    elapsed = time.perf_counter() - started

    model = getattr(embeddings, "model", None) or getattr(embeddings, "model_name", "unknown")
    print(f"backend: {type(embeddings).__name__}")
    print(f"model: {model}")
    print(f"dimension: {len(vector)}")
    print(f"latency: {elapsed:.2f}s")
    print(f"sample: {vector[:3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
