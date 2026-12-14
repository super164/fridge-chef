from fridgechef.recipes import Ingredient, Recipe
from fridgechef.tools import build_tools

RECIPES = [
    Recipe(
        id="tomato-egg",
        name="西红柿炒鸡蛋",
        category="vegetable_dish",
        ingredients=[Ingredient(name="西红柿"), Ingredient(name="鸡蛋")],
        steps=["打蛋", "翻炒"],
        minutes=15,
        difficulty="简单",
    ),
]


def test_build_tools_exposes_two_tools():
    tools = build_tools(RECIPES)
    assert [t.name for t in tools] == ["find_recipes", "get_recipe"]


def test_find_recipes_returns_summary_with_missing():
    find_recipes = build_tools(RECIPES)[0]
    result = find_recipes.invoke({"have": ["鸡蛋"]})
    assert result[0]["recipe_id"] == "tomato-egg"
    assert result[0]["missing_required"] == ["西红柿"]


def test_get_recipe_returns_full_steps():
    get_recipe = build_tools(RECIPES)[1]
    result = get_recipe.invoke({"recipe_id": "tomato-egg"})
    assert result["steps"] == ["打蛋", "翻炒"]