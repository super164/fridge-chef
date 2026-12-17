"""先 collect 采样，再 label 人工标注，最后 report 离线选阈值。"""

import argparse
import json

from fridgechef.config import PROJECT_ROOT
from fridgechef.recipes import load_recipes

DATA = PROJECT_ROOT / "data"
CACHE = DATA / "threshold_samples.json"
QUESTIONS = {
    "调参": [
        "暖胃的汤", "清爽的凉菜", "西红柿炒鸡蛋怎么做",
        "适合新手的早餐", "如何学习 Python 编程", "北京明天天气怎么样",
    ],
    "验证": [
        "适合冬天喝的热汤", "夏天解暑的饮品", "不酸的白菜做法",
        "如何安装 MySQL",
    ],
}


def save(samples):
    temp = CACHE.with_suffix(".tmp")
    temp.write_text(json.dumps(samples, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(CACHE)


def collect(samples):
    from dotenv import load_dotenv
    from fridgechef.rag import load_vectorstore

    load_dotenv()
    store = load_vectorstore()
    if store is None:
        raise SystemExit("找不到正式向量库。")
    for questions in QUESTIONS.values():
        for query in questions:
            if query in samples:
                continue
            results = store.similarity_search_with_score(query, k=5)
            if not results:
                raise SystemExit("未返回候选，请检查集合。")
            samples[query] = [
                {"id": doc.metadata["recipe_id"], "distance": float(score), "label": None}
                for doc, score in results
            ]
            save(samples)
            print(f"已保存 {query} 的 {len(results)} 条结果")


def label(samples):
    recipes = {r.id: r for r in load_recipes(DATA / "recipes.json")}
    for query, rows in samples.items():
        for row in rows:
            if row["label"] is not None:
                continue
            recipe = recipes[row["id"]]
            print(f"\n问题  {query}\n菜名  {recipe.name}\n{recipe.description}")
            print("食材  " + "、".join(i.name for i in recipe.ingredients))
            while True:
                answer = input("符合需求输入 1，不符合输入 0，查看步骤输入 s，暂停输入 q > ").strip()
                if answer == "q":
                    return
                if answer == "s":
                    print("\n".join(recipe.steps + recipe.tips))
                if answer in ("0", "1"):
                    row["label"] = int(answer)
                    save(samples)
                    break
    print("标注完成，运行 python -m scripts.eval_threshold report")


def metrics(rows, threshold):
    # 只统计已经召回的 Top 5，未进入候选集的菜谱没有人工标签。
    kept = [row for row in rows if row["distance"] <= threshold]
    hits = sum(row["label"] for row in kept)
    positives = sum(row["label"] for row in rows)
    precision = hits / len(kept) if kept else 0
    recall = hits / positives if positives else 0
    f1 = 2 * hits / (len(kept) + positives) if hits else 0
    return precision, recall, f1


def report(samples):
    groups = {}
    for group, queries in QUESTIONS.items():
        if any(not samples.get(q) for q in queries):
            raise SystemExit("采样不完整，请先运行 collect。")
        rows = [row for q in queries for row in samples[q]]
        if any(row["label"] not in (0, 1) for row in rows):
            raise SystemExit("还有未标注的候选，请先运行 label。")
        if len({row["label"] for row in rows}) < 2:
            raise SystemExit(f"{group}组需要同时包含相关和不相关样本。")
        groups[group] = rows

    train = groups["调参"]
    thresholds = sorted({row["distance"] for row in train})
    # 每个实际出现的距离都是一个可能的分界点。F1 相同时选更小的阈值。
    best = max(thresholds, key=lambda t: metrics(train, t)[2])
    print("距离上限       精确率   候选内召回率   F1")
    for t in thresholds:
        p, r, f = metrics(train, t)
        print(f"{t:10.6f}    {p:6.1%}      {r:6.1%}    {f:.3f}")
    print(f"初选规则  distance <= {best}")
    for group, rows in groups.items():
        p, r, f = metrics(rows, best)
        print(f"{group}组  精确率 {p:.1%}  候选内召回率 {r:.1%}  F1 {f:.3f}")
    for q in QUESTIONS["验证"]:
        kept = [row for row in samples[q] if row["distance"] <= best]
        print(f"{q}  保留 {len(kept)} 条，其中不相关 {sum(row['label'] == 0 for row in kept)} 条")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "label", "report"])
    action = parser.parse_args().action
    samples = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    if action == "collect":
        collect(samples)
    elif action == "label":
        if not samples:
            raise SystemExit("请先运行 collect。")
        label(samples)
    else:
        report(samples)


if __name__ == "__main__":
    main()
