import time

from dotenv import load_dotenv

from fridgechef.config import PROJECT_ROOT
from fridgechef.recipes import load_recipes
from fridgechef.rag import build_vectorstore

def main()->int:
    load_dotenv()
    recipes_path=PROJECT_ROOT/"data"/"recipes.json"

    #加载菜谱

    recipes=load_recipes(recipes_path)

    print(f"一共加载了{len(recipes)}条菜谱")
    start=time.perf_counter()

    store=build_vectorstore(recipes)

    elapsed=time.perf_counter()-start
    count=len(store.get(include=[])["ids"])

    print(f"向量数据库构建完成，共{count}条记录")
    print(f"构建耗时{elapsed:.2f}秒")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())


