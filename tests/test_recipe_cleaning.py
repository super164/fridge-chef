import pytest

from fridgechef.matching import match_recipes
from fridgechef.rag import recipe_documents
from fridgechef.recipes import Recipe
from scripts.build_recipes import parse_ingredients, parse_recipe, step_lines
from scripts.recipe_cleaning import parse_amounts, parse_minutes


@pytest.mark.parametrize(("text", "expected"), [
    ("整体耗时约 4 小时 20 分钟", 260),
    ("预计一个半小时", 90),
    ("半 小时", 30),
    ("大约二十五分钟", 25),
    ("一 刻钟", 15),
    ("15-20 分钟", 20),
    ("2–2.5 小时", 150),
    ("操作 30 分钟，另需至少 2 小时冷藏", 150),
    ("备菜 7 分钟，烹饪 10 分钟，总共约 17 分钟", 17),
    ("总耗时约 3 小时，其中手动操作时间约 20 分钟", 180),
    ("蒸十几分钟", None),
    ("普通锅三小时，高压锅一小时", None),
    ("烤熟即可", None),
])
def test_minutes(text, expected):
    assert parse_minutes(text) == expected


def test_amount_formats_and_formula():
    amounts = parse_amounts("""
- 鸡蛋 = 1.5 个 * 份数，向上取整
- 鳝丝 400 g
- 盐：适量
- 125ml 淡奶油
- 八角两个，干辣椒五个
- 牛奶: 200g
""")
    assert amounts == {
        "鸡蛋": "1.5 个 * 份数，向上取整", "鳝丝": "400 g", "盐": "适量",
        "淡奶油": "125ml", "八角": "两个", "干辣椒": "五个", "牛奶": "200g",
    }


def test_optional_and_alternatives():
    items = parse_ingredients("""
- [可选] 柠檬汁或白醋
- 老抽（上色用，可选）
- 花椒：可选
- 可选：黄油
- （可选）：鸡蛋，青菜
- 鸡蛋
- Masala 粉（品牌可选 Shan）
- （色拉油 或 菜籽油） 1000 ml
- 蒜（切片、切末均可）
- 清水 720g + 600g
- 过滤豆浆渣的纱布一块
- 筷子一双
- 港式奶茶过滤袋
- 耐热容器，用于开水去皮
""", {})
    assert {i["name"] for i in items if i["optional"]} == {
        "柠檬汁或白醋", "老抽", "花椒", "黄油", "青菜",
    }
    assert {i["name"]: i["amount"] for i in items if not i["optional"]} == {
        "鸡蛋": "", "Masala 粉": "", "色拉油 或 菜籽油": "1000 ml",
        "蒜": "", "清水": "720g + 600g",
    }


def test_keep_table_content():
    assert step_lines("| 重量 | 时间 |\n|---|---|\n| 450g | 6.5 分钟 |") == [
        "重量，时间", "450g，6.5 分钟",
    ]


def test_parse_through_matching_and_document(tmp_path):
    path = tmp_path / "dishes" / "test" / "红烧鱼头.md"
    path.parent.mkdir(parents=True)
    footer = "如果您遵循本指南的制作流程而发现有问题或可以改进的流程，请提出 Issue 或 Pull request 。"
    path.write_text(f"""# 红烧鱼头的做法
![预览](./鱼头.jpg)
**咸鲜**下饭，约半小时。
预估烹饪难度：★★
预估卡路里：100 大卡
## 必备原料和工具
- 鱼头一个
- 葱、姜、干辣椒
- 炒锅
## 计算
- 姜 10g
## 操作
- [腌制](../腌制.md)后用**中火**煮。
- ![图片](./过程.jpg)
## 附加内容
- {footer}
{footer}
- 本指南中的鱼头可以换成鱼块。
""", encoding="utf-8")
    recipe = Recipe.model_validate(parse_recipe(path, tmp_path))
    assert recipe.description == "咸鲜下饭，约半小时。"
    assert recipe.steps == ["腌制后用中火煮。"]
    assert recipe.tips == ["本指南中的鱼头可以换成鱼块。"]
    assert match_recipes([recipe], ["姜"])[0].matched_user == ["姜"]
    assert match_recipes([recipe], ["姜"], avoid=["辣"]) == []
    doc, = recipe_documents([recipe])
    assert recipe.description in doc.page_content
    assert doc.metadata["recipe_id"] == recipe.id
    assert doc.metadata["minutes"] == 30


def test_legacy_recipe_without_description():
    doc, = recipe_documents([Recipe(id="a", name="油酥", steps=["搅拌"])])
    assert "提示" not in doc.page_content and "简介" not in doc.page_content
    assert "minutes" not in doc.metadata


def test_amount_tables_and_formulas():
    amounts = parse_amounts("""
|原料|数量|单位|
|:---:|:---:|:---:|
|冰糖|200|ml|

| 原料 | 1 份 | 3 份 |
| --- | --- | --- |
| 鸡蛋 | 1 个 | 3 个 |

* 15ml 醋 * 份数
* 牛肉用量为 250 g/人
* 火腿（份数*2 个）
""")
    assert amounts == {
        "冰糖": "200 ml", "鸡蛋": "1 份：1 个；3 份：3 个",
        "醋": "15ml * 份数", "牛肉": "250 g/人", "火腿": "份数*2 个",
    }
