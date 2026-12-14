"""按食材覆盖率匹配菜谱。"""

from pydantic import BaseModel, Field

from fridgechef.recipes import Recipe, normalize_ingredient

PANTRY = {"油", "盐", "酱油", "醋", "糖", "料酒", "淀粉"}

AVOID_MAP = {
    "辣": ["辣椒", "干辣椒", "花椒", "豆瓣酱", "辣椒油", "小米椒", "辣椒粉"],
    "香菜": ["香菜"],
    "海鲜": ["虾", "蟹", "鱼", "贝", "蛤蜊", "鱿鱼", "章鱼"],
}

_DIFFICULTY_RANK = {"简单": 0, "中等": 1, "困难": 2}


class MatchResult(BaseModel):
    recipe_id: str
    name: str
    minutes: int | None
    difficulty: str | None
    coverage: float
    matched: list[str] = Field(default_factory=list)
    matched_user: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    missing_optional: list[str] = Field(default_factory=list)
    time_unknown: bool = False


def expand_avoid(avoid: list[str] | None) -> set[str]:
    result: set[str] = set()
    for term in avoid or []:
        key = term.strip()
        for prefix in ("不吃", "不要", "不能吃", "忌口", "忌"):
            if key.startswith(prefix):
                key = key[len(prefix):].strip()
                break
        for mapped in AVOID_MAP.get(key, [key]):
            normalized = normalize_ingredient(mapped)
            if normalized:
                result.add(normalized)
    return result


def match_recipes(
    recipes: list[Recipe],
    have: list[str],
    max_minutes: int | None = None,
    avoid: list[str] | None = None,
    limit: int = 5,
) -> list[MatchResult]:
    have_set = {normalize_ingredient(item) for item in have if item.strip()}
    available = have_set | PANTRY
    avoid_set = expand_avoid(avoid)
    results: list[MatchResult] = []

    for recipe in recipes:
        required = [item for item in recipe.ingredients if not item.optional]
        optional = [item for item in recipe.ingredients if item.optional]

        required_names = [normalize_ingredient(item.name) for item in required]
        matched_user = [
            item.name for item, name in zip(required, required_names) if name in have_set
        ]

        # 只保留真正用到用户现有食材的菜；否则“缺料最少”的无关菜会挤掉相关菜
        if have_set and not matched_user:
            continue

        if avoid_set.intersection(required_names):
            continue

        if max_minutes is not None and recipe.minutes is not None and recipe.minutes > max_minutes:
            continue

        matched = [
            item.name for item, name in zip(required, required_names) if name in available
        ]
        missing_required = [
            item.name for item, name in zip(required, required_names) if name not in available
        ]
        missing_optional = [
            item.name
            for item in optional
            if normalize_ingredient(item.name) not in available
        ]

        coverage = len(matched) / len(required) if required else 1.0
        results.append(MatchResult(
            recipe_id=recipe.id,
            name=recipe.name,
            minutes=recipe.minutes,
            difficulty=recipe.difficulty,
            coverage=coverage,
            matched=matched,
            matched_user=matched_user,
            missing_required=missing_required,
            missing_optional=missing_optional,
            time_unknown=recipe.minutes is None,
        ))

    results.sort(key=lambda item: (
        len(item.missing_required),
        -len(item.matched_user),
        -item.coverage,
        item.minutes is None,
        item.minutes if item.minutes is not None else 9999,
        _DIFFICULTY_RANK.get(item.difficulty, 1),
        item.name,
    ))
    return results[:limit]
