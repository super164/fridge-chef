"""单条菜谱的离线读写练习。运行 python -m examples.chroma_demo。"""

from langchain_chroma import Chroma
from langchain_core.embeddings import DeterministicFakeEmbedding

from fridgechef.config import PROJECT_ROOT
from fridgechef.rag import recipe_documents
from fridgechef.recipes import load_recipes


def main() -> None:
    recipes = load_recipes(PROJECT_ROOT / "data" / "recipes.json")
    recipe = next(r for r in recipes if r.name == "油酥")
    doc = recipe_documents([recipe])[0]
    recipe_id = doc.metadata["recipe_id"]

    # 模拟向量只用来练习读写。没有指定持久化目录，退出后数据即消失。
    store = Chroma(
        collection_name="recipe_demo",
        embedding_function=DeterministicFakeEmbedding(size=8),
        persist_directory=str(PROJECT_ROOT / "data" / "recipe_demo"),
    )
    # store.add_documents(documents=[doc], ids=[recipe_id])

    # 按 ID 读取，无需再向量化查询。
    result = store.get(ids=[recipe_id], include=["documents", "metadatas", "embeddings"])
    assert result["documents"] == [doc.page_content]
    assert result["metadatas"] == [doc.metadata]
    print("记录 ID", result["ids"][0])
    print("元数据", result["metadatas"][0])
    print("模拟向量维度", len(result["embeddings"][0]))
    print(result["documents"][0])


if __name__ == "__main__":
    main()
