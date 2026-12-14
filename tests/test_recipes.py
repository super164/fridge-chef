from pathlib import Path

import pytest

from fridgechef.recipes import load_recipes, normalize_ingredient


@pytest.mark.parametrize("raw,expected", [
    ("半棵白菜", "白菜"),
    ("2 个西红柿", "西红柿"),
    ("番茄", "西红柿"),
    ("马铃薯", "土豆"),
    ("五花肉", "猪肉"),
    ("猪里脊", "猪肉"),
    ("肉丝", "猪肉"),
    ("西芹", "芹菜"),
    ("一小把香菜", "香菜"),
    ("鸡蛋 3 个", "鸡蛋"),
    (" 豆腐 ", "豆腐"),
    ("猪肉（推荐五花肉）", "猪肉"),
    ("食用油", "油"),
    ("白糖", "糖"),
    ("干辣椒", "辣椒"),
    ("小葱", "葱"),
    ("蒜片", "蒜"),
    ("姜丝", "姜"),
    ("圆白菜", "包菜"),
    ("生抽", "酱油"),
    ("适量盐", "盐"),
    ("三文鱼", "三文鱼"),
])
def test_normalize_ingredient(raw, expected):
    assert normalize_ingredient(raw) == expected


def test_load_recipes_reads_fixture():
    recipes = load_recipes(Path("tests/fixtures/recipes_min.json"))
    assert len(recipes) == 2
    assert recipes[0].name == "西红柿炒鸡蛋"
    assert recipes[0].ingredients[0].name == "西红柿"
