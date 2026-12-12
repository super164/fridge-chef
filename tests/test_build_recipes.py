import json
from pathlib import Path

from scripts.build_recipes import build_all, is_tool, parse_recipe

SAMPLE = """# 西红柿炒鸡蛋的做法

一道家常菜，大约只需 15 分钟。

预估烹饪难度：★★

预估卡路里：252 大卡

## 必备原料和工具

* 西红柿
* 鸡蛋
* 食用油
* 盐
* 糖（可选）
* 葱花（可选）
* 炒锅

## 计算

每次制作前需要确定计划做几份。一份正好够 1 个人食用

总量：

* 西红柿 = 1 个（约 180g） * 份数
* 鸡蛋 = 1.5 个 * 份数，向上取整
* 食用油 = 4ml * 鸡蛋/个
* 盐 = 1.5-2g * 份数
* 糖 = 0-2g * 份数
* 葱花 = 0-10g * 份数

## 操作

1. 西红柿洗净
2. 可选：去掉西红柿的外表皮

  - 开水烫表皮，然后将西红柿放入冷水，剥去外皮

3. 西红柿去蒂，切成小块

## 附加内容

- 快速做法：直接与鸡蛋一起翻炒
"""

SAMPLE_SUB = """# 啤酒鸭的做法

## 必备原料和工具

* 鸭肉
* 啤酒
* 炒锅

## 计算

### 辅料

* 鸭肉 = 500g
* 啤酒 = 1 瓶

## 操作

### 焯水

1. 鸭肉焯水

### 开始煮

2. 加啤酒炖
"""


def write_sample(tmp_path: Path, relative: str, text: str) -> Path:
    path = tmp_path / "dishes" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_parse_recipe_extracts_fields(tmp_path: Path):
    md = write_sample(tmp_path, "vegetable_dish/西红柿炒鸡蛋.md", SAMPLE)
    recipe = parse_recipe(md, tmp_path)

    assert recipe["name"] == "西红柿炒鸡蛋"
    assert recipe["category"] == "vegetable_dish"
    assert recipe["minutes"] == 15
    assert recipe["difficulty"] == "简单"
    assert recipe["servings"] == 1
    assert recipe["servings_estimated"] is False

    names = [item["name"] for item in recipe["ingredients"]]
    assert names == ["西红柿", "鸡蛋", "食用油", "盐", "糖", "葱花"]
    assert "炒锅" not in names

    by_name = {item["name"]: item for item in recipe["ingredients"]}
    assert by_name["西红柿"]["amount"].startswith("1 个")
    assert by_name["糖"]["optional"] is True
    assert by_name["葱花"]["optional"] is True
    assert by_name["鸡蛋"]["optional"] is False

    assert recipe["steps"][0] == "西红柿洗净"
    assert any("开水烫表皮" in step for step in recipe["steps"])
    assert any("快速做法" in tip for tip in recipe["tips"])


def test_parse_recipe_handles_subheadings_and_missing_fields(tmp_path: Path):
    md = write_sample(tmp_path, "meat_dish/啤酒鸭.md", SAMPLE_SUB)
    recipe = parse_recipe(md, tmp_path)

    assert recipe["name"] == "啤酒鸭"
    assert recipe["minutes"] is None
    assert recipe["difficulty"] is None
    assert recipe["servings"] == 2
    assert recipe["servings_estimated"] is True

    names = [item["name"] for item in recipe["ingredients"]]
    assert names == ["鸭肉", "啤酒"]
    by_name = {item["name"]: item for item in recipe["ingredients"]}
    assert by_name["鸭肉"]["amount"] == "500g"
    assert by_name["啤酒"]["amount"] == "1 瓶"

    assert "焯水" in recipe["steps"]
    assert "鸭肉焯水" in recipe["steps"]
    assert "开始煮" in recipe["steps"]
    assert "加啤酒炖" in recipe["steps"]


def test_build_all_skips_template_and_readme(tmp_path: Path):
    write_sample(tmp_path, "vegetable_dish/西红柿炒鸡蛋.md", SAMPLE)
    write_sample(tmp_path, "template/示例菜.md", SAMPLE)
    write_sample(tmp_path, "README.md", SAMPLE)

    out = tmp_path / "recipes.json"
    report_path = tmp_path / "parse_report.json"
    report = build_all(tmp_path, out, report_path)

    assert report["total"] == 3
    assert report["parsed"] == 1
    assert report["failed"] == 0
    assert report["skipped"] == 2

    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert data[0]["id"] == "vegetable_dish/西红柿炒鸡蛋"

    saved_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved_report["parsed"] == 1


def test_parse_recipe_supports_dash_and_plus_bullets(tmp_path: Path):
    sample = """# 测试菜的做法

## 必备原料和工具

- 西红柿
+ 鸡蛋

## 计算

- 西红柿 = 1 个
+ 鸡蛋 = 2 个

## 操作

- 切
+ 炒
"""
    md = write_sample(tmp_path, "test/测试菜.md", sample)
    recipe = parse_recipe(md, tmp_path)

    assert [item["name"] for item in recipe["ingredients"]] == ["西红柿", "鸡蛋"]
    assert recipe["steps"] == ["切", "炒"]


def test_is_tool_filters_tools_but_keeps_food():
    assert is_tool("炒锅")
    assert is_tool("搅拌器")
    assert is_tool("厨房纸")
    assert is_tool("烘焙纸")
    assert is_tool("小刀（或者可以去除夹心的工具）")
    assert not is_tool("火锅底料")
    assert not is_tool("刀豆")
    assert not is_tool("杯面")
    assert not is_tool("盒装豆腐")
    assert not is_tool("有机酱油")
    assert not is_tool("网购蛋挞液 1 盒，蛋挞皮 1 盒")
    assert not is_tool("1 袋半成品薯条")
    assert not is_tool("未过期的一袋速冻水饺")
