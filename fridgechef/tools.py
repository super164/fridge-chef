from fridgechef.matching import match_recipes
from fridgechef.recipes import Recipe
from langchain.tools import tool

def build_tools(recipes:list[Recipe]):
    @tool
    def find_recipes(
            have:list[str],
            max_minutes:int | None = None,
            avoid:list[str] | None = None,
            limit:int = 50,
    ) -> list[dict]:
        """根据用户现有的食材推荐菜谱，返回候选、材料、时长。"""
        results =match_recipes(recipes,have,max_minutes,avoid,limit)

        return [item.model_dump() for item in results]


    @tool
    def get_recipe(recipe_id:str)->dict:
        """按照菜谱id获取完整的步骤和用料"""
        for recipe in recipes:
            if recipe.id==recipe_id:
                return recipe.model_dump()
        return {"error":f"没有找到相对应的菜谱:{recipe_id}"}

    return [find_recipes,get_recipe]

