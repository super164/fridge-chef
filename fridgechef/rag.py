"""Embedding 配置（RAG 阶段）。"""

import os
from typing import Mapping
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from fridgechef.recipes import Recipe
from pathlib import Path
from langchain_chroma import Chroma
from fridgechef.config import PROJECT_ROOT


CHROMA_DIR=PROJECT_ROOT / "data" / "chroma"
COLLECTION_NAME="fridgechef_recipes"

class EmbeddingConfigError(Exception):
    """embedding 配置缺失或非法。"""


def get_embeddings(env: Mapping[str, str] | None = None) -> Embeddings:
    """按 .env 配置创建 embedding 对象。

    EMBEDDING_BACKEND=openai_compatible（默认）：
        EMBEDDING_BASE_URL / EMBEDDING_API_KEY / EMBEDDING_MODEL
    EMBEDDING_BACKEND=local：
        EMBEDDING_MODEL，例如 BAAI/bge-small-zh-v1.5
    """
    values = os.environ if env is None else env
    backend = (values.get("EMBEDDING_BACKEND") or "openai_compatible").strip().lower()
    model = (values.get("EMBEDDING_MODEL") or "").strip()

    if backend == "local":
        if not model:
            raise EmbeddingConfigError("缺少 EMBEDDING_MODEL")
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
        except ImportError as exc:
            raise EmbeddingConfigError(
                "本地 embedding 需要安装 langchain-huggingface 和 sentence-transformers"
            ) from exc
        return HuggingFaceEmbeddings(model_name=model)

    if backend != "openai_compatible":
        raise EmbeddingConfigError(
            f"EMBEDDING_BACKEND 只支持 openai_compatible / local，收到：{backend}"
        )

    base_url = (values.get("EMBEDDING_BASE_URL") or "").strip()
    api_key = (values.get("EMBEDDING_API_KEY") or "").strip()
    missing = [
        name
        for name, value in (
            ("EMBEDDING_BASE_URL", base_url),
            ("EMBEDDING_API_KEY", api_key),
            ("EMBEDDING_MODEL", model),
        )
        if not value
    ]
    if missing:
        raise EmbeddingConfigError("缺少：" + "、".join(missing))

    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(
        model=model,
        base_url=base_url,
        api_key=api_key,
        # 第三方 OpenAI 兼容接口未必支持 token 数组输入，直接发原文更稳
        check_embedding_ctx_length=False,
        chunk_size=10,
    )


def recipe_documents(recipes: list[Recipe]) -> list[Document]:
    documents = []
    for recipe in recipes:
        ingredients = "、".join(item.name for item in recipe.ingredients)
        lines = [f"菜名：{recipe.name}"]
        if recipe.description:
            lines.append(f"简介：{recipe.description}")
        lines.append(f"食材：{ingredients}")
        lines.append("步骤：" + "\n".join(recipe.steps))
        if recipe.tips:
            lines.append("提示：" + "\n".join(recipe.tips))
        metadata = {
            "recipe_id": recipe.id,
            "name": recipe.name,
            "category": recipe.category,
        }
        if recipe.minutes is not None:
            metadata["minutes"] = recipe.minutes
        documents.append(Document(page_content="\n".join(lines), metadata=metadata))
    return documents


def load_vectorstore(
        persist_dir:Path=CHROMA_DIR,
        embeddings:Embeddings|None=None,
)->Chroma |None :
    if not(persist_dir/"chroma.sqlite3").exists():
        return None
    if embeddings is None:
        embeddings=get_embeddings()

    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
        create_collection_if_not_exists=False
    )


def build_vectorstore(
    recipes: list[Recipe],
    persist_dir: Path = CHROMA_DIR,
    embeddings: Embeddings | None = None,
    reset: bool = False,
) -> Chroma:
    if embeddings is None:
        embeddings=get_embeddings()

    docs=recipe_documents(recipes)
    ids=[doc.metadata["recipe_id"] for doc in docs]

    store=Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )
    if reset:
        store.reset_collection()

    store.add_documents(documents=docs, ids=ids)

    return store





