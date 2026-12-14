import pytest

from fridgechef.matching import match_recipes
from fridgechef.recipes import Ingredient, Recipe


@pytest.fixture
def recipes():
    return [
        Recipe(
            id="tomato-egg",
            name="西红柿炒鸡蛋",
            category="vegetable_dish",
            ingredients=[
                Ingredient(name="西红柿"),
                Ingredient(name="鸡蛋"),
                Ingredient(name="盐"),
                Ingredient(name="葱", optional=True),
            ],
            steps=["..."],
            minutes=15,
            difficulty="简单",
        ),
        Recipe(
            id="cabbage",
            name="手撕包菜",
            category="vegetable_dish",
            ingredients=[
                Ingredient(name="包菜"),
                Ingredient(name="干辣椒"),
            ],
            steps=["..."],
            minutes=None,
        ),
        Recipe(
            id="mapo",
            name="麻婆豆腐",
            category="meat_dish",
            ingredients=[
                Ingredient(name="豆腐"),
                Ingredient(name="豆瓣酱"),
                Ingredient(name="花椒"),
            ],
            steps=["..."],
            minutes=20,
        ),
        Recipe(
            id="pork",
            name="青椒炒肉",
            category="meat_dish",
            ingredients=[
                Ingredient(name="五花肉"),
                Ingredient(name="青椒"),
            ],
            steps=["..."],
            minutes=10,
            difficulty="简单",
        ),
    ]


def test_exact_match_has_no_missing_required(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"])[0]
    assert result.recipe_id == "tomato-egg"
    assert result.missing_required == []
    assert result.missing_optional == ["葱"]
    assert result.coverage == 1.0


def test_missing_required_is_listed(recipes):
    result = match_recipes(recipes, ["包菜"])[0]
    assert result.recipe_id == "cabbage"
    assert result.missing_required == ["干辣椒"]


def test_pantry_staples_are_assumed(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"])[0]
    assert "盐" not in result.missing_required


def test_avoid_spicy_expands_to_ingredients(recipes):
    result = match_recipes(recipes, ["包菜"], avoid=["辣"])
    assert all(item.recipe_id != "cabbage" for item in result)


def test_avoid_prefix_is_understood(recipes):
    result = match_recipes(recipes, ["包菜"], avoid=["不吃辣"])
    assert all(item.recipe_id != "cabbage" for item in result)


def test_unknown_minutes_included_with_flag(recipes):
    result = match_recipes(recipes, ["包菜"], max_minutes=10)[0]
    assert result.recipe_id == "cabbage"
    assert result.time_unknown is True


def test_known_over_time_is_filtered(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"], max_minutes=10)
    assert all(item.recipe_id != "tomato-egg" for item in result)


def test_only_recipes_using_have_are_returned(recipes):
    result = match_recipes(recipes, ["猪肉"])
    assert [item.recipe_id for item in result] == ["pork"]
    assert result[0].matched_user == ["五花肉"]


def test_matched_user_excludes_pantry(recipes):
    result = match_recipes(recipes, ["鸡蛋", "西红柿"])[0]
    assert set(result.matched_user) == {"鸡蛋", "西红柿"}
    assert "盐" not in result.matched_user
