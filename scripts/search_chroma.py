from dotenv import load_dotenv
from fridgechef.rag import load_vectorstore
from typing import Any
def main()->int:
    load_dotenv()

    store=load_vectorstore()
    if store is None:
        print("向量数据库不存在")
        return 1

    #用户查询的内容
    query="清淡素菜"

    filters: dict[str, Any] = {
        "$and": [
            {"minutes": {"$gte": 10}},
            {"minutes": {"$lte": 30}},
            {"category": {"$eq": "vegetable_dish"}}
        ]
    }
    result=store.similarity_search_with_score(
        query=query,
        k=5,
        filter=filters
    )

    for doc,score in result:
        print("="*50)
        print("菜名：",doc.metadata["name"])
        print("制作时间：",doc.metadata.get("minutes"))
        print("菜谱内容：",doc.page_content)
        print("距离分数：",score)

    return 0


if __name__=="__main__":
    raise SystemExit(main())