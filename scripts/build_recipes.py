"""把 HowToCook 的 Markdown 解析成 data/recipes.json。"""

import json
import re
from pathlib import Path

RAW_ROOT = Path("data/raw/HowToCook")
OUT_PATH = Path("data/recipes.json")
REPORT_PATH = Path("data/parse_report.json")

TOOL_WORDS = {
    "锅", "炒锅", "平底锅", "不粘锅", "高压锅", "蒸锅", "汤锅", "奶锅",
    "砂锅", "电饭煲", "烤箱", "微波炉", "空气炸锅", "电饼铛", "电水壶",
    "刀", "菜刀", "铲", "锅铲", "勺", "漏勺", "碗", "盘", "筷子",
    "案板", "砧板", "筛子", "温度计", "厨房纸", "保鲜膜", "锡纸",
    "烤盘", "烤架", "搅拌机", "料理机", "打蛋器", "擀面杖", "模具",
    "秤", "量杯", "量勺", "牙签", "竹签", "棉线", "剪刀", "夹子",
    "保鲜盒", "密封盒", "饭盒", "塑料盒", "玻璃盒", "分格盒",
    "密封袋", "保鲜袋", "裱花袋", "过滤袋", "茶包袋", "奶茶过滤袋",
    "罐子", "瓦罐", "密封罐", "玻璃罐", "陶瓷罐",
    "试剂瓶", "玻璃瓶", "密封瓶", "塑料瓶", "油瓶",
    "塑料桶", "水桶", "油桶", "量筒", "烘焙纸", "烤纸",
    "滤网", "筛网", "烤网", "漏网", "网筛", "蒸网",
    "雪克瓶", "捣药罐", "披萨石",
}

# 工具/容器常见词。原料节里经常混入“炒锅”“小碗”“保鲜膜”等。
TOOL_HINTS = (
    "锅", "刀", "碗", "盘", "杯", "勺", "铲", "夹", "模具", "烤盘", "烤箱",
    "微波炉", "电饭煲", "搅拌机", "打蛋器", "榨汁机", "料理机", "破壁机",
    "温度计", "秤", "炉", "灶", "蒸笼", "蒸架", "烤网", "滤网", "筛网",
    "容器", "工具", "保鲜膜", "锡纸", "锡箔", "铝箔", "油纸", "厨房纸",
    "吸油纸", "手套", "牙签", "竹签", "棉线", "剪刀", "定时器", "量杯",
    "量勺", "打火机", "搅拌器", "压汁器", "刨丝器", "擦丝器", "削皮刀",
    "刮刀", "餐刀", "水果刀", "笊篱", "盆", "盖", "架",
    "壶", "机", "器",
)

# 这些是食物，即使含有工具词也不能过滤。
FOOD_EXCEPTIONS = (
    "火锅", "锅巴", "锅贴", "锅盔", "刀豆", "刀鱼", "刀削面",
    "杯面", "杯装", "盒装", "盒饭", "袋装", "袋泡", "罐装", "瓶装",
    "桶装", "有机", "夹心", "盆菜", "盖菜", "盖浇饭", "网纹瓜", "盘菜",
)


def is_tool(name: str) -> bool:
    name = re.sub(r"[（(][^）)]*[）)]", "", name).strip()
    if not name:
        return False
    if name in TOOL_WORDS:
        return True
    if any(food in name for food in FOOD_EXCEPTIONS):
        return False
    return any(hint in name for hint in TOOL_HINTS)

SECTION_ALIASES = {
    "ingredients": {"必备原料和工具", "原料", "食材", "必备原料"},
    "amounts": {"计算", "份量"},
    "steps": {"操作", "步骤", "做法"},
    "tips": {"附加内容", "小贴士", "提示"},
}


def split_sections(text: str) -> tuple[str, dict[str, str]]:
    """按 '## ' 切章节，保留 '### ' 子标题在章节内容里。"""
    preamble: list[str] = []
    sections: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []

    for line in text.splitlines():
        if line.startswith("## "):
            if current is None:
                preamble = buffer
            else:
                sections[current] = "\n".join(buffer).strip()
            current = line[3:].strip()
            buffer = []
        else:
            buffer.append(line)

    if current is None:
        preamble = buffer
    else:
        sections[current] = "\n".join(buffer).strip()

    return "\n".join(preamble).strip(), sections


def get_section(sections: dict[str, str], key: str) -> str:
    for name in SECTION_ALIASES[key]:
        if name in sections:
            return sections[name]
    return ""


def list_items(text: str) -> list[str]:
    """取出 '* '、'- '、'1. ' 开头的列表项。"""
    items = []
    for line in text.splitlines():
        stripped = line.strip()
        match = re.match(r"^(?:[+*-]|\d+\.)\s+(.*)$", stripped)
        if match:
            item = match.group(1).strip()
            if item:
                items.append(item)
    return items


def step_lines(text: str) -> list[str]:
    """步骤：保留顺序，去掉列表符号；### 子标题保留为文本。"""
    steps = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("---"):
            continue
        if stripped.startswith("###"):
            stripped = stripped.lstrip("#").strip()
        else:
            stripped = re.sub(r"^(?:[+*-]|\d+\.)\s+", "", stripped)
        if stripped:
            steps.append(stripped)
    return steps


def parse_amounts(text: str) -> dict[str, str]:
    amounts: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        stripped = re.sub(r"^(?:[+*-]|\d+\.)\s+", "", stripped)
        if "=" not in stripped:
            continue
        name, amount = stripped.split("=", 1)
        name = name.strip()
        amount = amount.strip()
        if name and amount:
            amounts[name] = amount
    return amounts


def parse_ingredients(text: str, amounts: dict[str, str]) -> list[dict]:
    ingredients = []
    seen: dict[str, dict] = {}
    for item in list_items(text):
        optional = bool(re.search(r"[（(]\s*可选[^）)]*[）)]", item))
        name = re.sub(r"[（(]\s*可选[^）)]*[）)]", "", item).strip()
        if not name or is_tool(name):
            continue
        if name in seen:
            seen[name]["optional"] = seen[name]["optional"] and optional
            continue
        entry = {
            "name": name,
            "amount": amounts.get(name, ""),
            "optional": optional,
        }
        seen[name] = entry
        ingredients.append(entry)
    return ingredients


def parse_difficulty(stars: str) -> str:
    count = stars.count("★")
    if count <= 2:
        return "简单"
    if count == 3:
        return "中等"
    return "困难"


def parse_recipe(md_path: Path, root: Path) -> dict | None:
    text = md_path.read_text(encoding="utf-8")
    preamble, sections = split_sections(text)

    title = ""
    for line in preamble.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    name = re.sub(r"的做法$", "", title).strip()
    if not name:
        return None

    amounts = parse_amounts(get_section(sections, "amounts"))
    ingredients = parse_ingredients(get_section(sections, "ingredients"), amounts)
    steps = step_lines(get_section(sections, "steps"))
    if not ingredients or not steps:
        return None

    relative = md_path.relative_to(root / "dishes")
    recipe_id = relative.with_suffix("").as_posix()
    category = relative.parts[0] if len(relative.parts) > 1 else ""

    servings_match = re.search(r"一份.*?(\d+)\s*个人", preamble + "\n" + get_section(sections, "amounts"))
    servings = int(servings_match.group(1)) if servings_match else 2

    minutes_match = re.search(r"(\d+)\s*分钟", preamble)
    minutes = int(minutes_match.group(1)) if minutes_match else None

    difficulty_match = re.search(r"预估烹饪难度[：:]\s*([★☆]+)", preamble)
    difficulty = parse_difficulty(difficulty_match.group(1)) if difficulty_match else None

    tips = step_lines(get_section(sections, "tips"))

    return {
        "id": recipe_id,
        "name": name,
        "category": category,
        "ingredients": ingredients,
        "steps": steps,
        "servings": servings,
        "servings_estimated": servings_match is None,
        "minutes": minutes,
        "difficulty": difficulty,
        "tips": tips,
        "source_path": md_path.relative_to(root).as_posix(),
    }


def build_all(raw_root: Path, out_path: Path, report_path: Path) -> dict:
    dishes_root = raw_root / "dishes"
    files = sorted(dishes_root.rglob("*.md"))
    recipes = []
    failed = []
    skipped = []

    for md_path in files:
        relative = md_path.relative_to(raw_root)
        if "template" in relative.parts:
            skipped.append({"path": relative.as_posix(), "reason": "template"})
            continue
        if md_path.name.lower() == "readme.md":
            skipped.append({"path": relative.as_posix(), "reason": "readme"})
            continue

        try:
            recipe = parse_recipe(md_path, raw_root)
        except Exception as exc:  # noqa: BLE001 - 记录后继续
            failed.append({"path": relative.as_posix(), "reason": f"{type(exc).__name__}: {exc}"})
            continue

        if recipe is None:
            failed.append({"path": relative.as_posix(), "reason": "missing ingredients or steps"})
            continue
        recipes.append(recipe)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(recipes, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "total": len(files),
        "parsed": len(recipes),
        "failed": len(failed),
        "skipped": len(skipped),
        "failures": failed,
        "skips": skipped,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> int:
    report = build_all(RAW_ROOT, OUT_PATH, REPORT_PATH)
    print(f"total={report['total']} parsed={report['parsed']} failed={report['failed']} skipped={report['skipped']}")
    if report["failed"]:
        print(f"失败明细见 {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
