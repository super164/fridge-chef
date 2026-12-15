"""菜谱数据模型、加载与食材归一化。"""

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

_NUM = r"[0-9一二两三四五六七八九十百半几\.]+"
_UNIT = r"(?:小|大)?(?:个|根|棵|颗|把|斤|克|g|kg|ml|毫升|升|勺|片|块|只|条|份|碗|杯|粒|朵|头|瓣|段|寸|厘米|cm)"
_QTY_WITH_UNIT = rf"(?:约|大概|大约)?\s*{_NUM}\s*{_UNIT}"
_QTY_BARE = rf"(?:约|大概|大约)?\s*{_NUM}(?=\s)"

_SYNONYMS = {
    "番茄": "西红柿",
    "马铃薯": "土豆",
    "洋芋": "土豆",
    "五花肉": "猪肉",
    "猪里脊": "猪肉",
    "里脊": "猪肉",
    "里脊肉": "猪肉",
    "猪瘦肉": "猪肉",
    "肉丝": "猪肉",
    "肉末": "猪肉",
    "肉片": "猪肉",
    "肉馅": "猪肉",
    "西芹": "芹菜",
    "香芹": "芹菜",
    "圆白菜": "包菜",
    "卷心菜": "包菜",
    "小葱": "葱",
    "大葱": "葱",
    "香葱": "葱",
    "葱花": "葱",
    "葱白": "葱",
    "葱段": "葱",
    "蒜头": "蒜",
    "大蒜": "蒜",
    "蒜片": "蒜",
    "蒜末": "蒜",
    "蒜瓣": "蒜",
    "生姜": "姜",
    "姜片": "姜",
    "姜丝": "姜",
    "姜末": "姜",
    "食用油": "油",
    "植物油": "油",
    "花生油": "油",
    "玉米油": "油",
    "橄榄油": "油",
    "生抽": "酱油",
    "老抽": "酱油",
    "食用盐": "盐",
    "食盐": "盐",
    "白糖": "糖",
    "砂糖": "糖",
    "冰糖": "糖",
    "红糖": "糖",
    "陈醋": "醋",
    "米醋": "醋",
    "白醋": "醋",
    "黄酒": "料酒",
    "生粉": "淀粉",
    "干辣椒": "辣椒",
    "小米椒": "辣椒",
    "小米辣": "辣椒",
    "辣椒粉": "辣椒",
    "辣椒油": "辣椒",
}


class Ingredient(BaseModel):
    name: str
    amount: str = ""
    optional: bool = False


class Recipe(BaseModel):
    id: str
    name: str
    category: str = ""
    description: str = ""
    ingredients: list[Ingredient] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    servings: int = 2
    servings_estimated: bool = True
    minutes: int | None = None
    difficulty: str | None = None
    tips: list[str] = Field(default_factory=list)
    source_path: str = ""


def load_recipes(path: Path) -> list[Recipe]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"菜谱文件应为 JSON 数组：{path}")
    return [Recipe.model_validate(item) for item in raw]


def normalize_ingredient(raw: str) -> str:
    name = raw.strip()
    if not name:
        return ""

    # 去掉括号注释，例如“西红柿（约 180g）”“猪肉（推荐五花肉）”
    name = re.sub(r"[（(][^）)]*[）)]", "", name).strip()

    # 去掉开头/结尾的数量与单位，例如“2 个”“半棵”“一小把”“3 个”
    name = re.sub(rf"^{_QTY_WITH_UNIT}\s*", "", name)
    name = re.sub(rf"^{_QTY_BARE}\s*", "", name)
    name = re.sub(rf"\s*{_QTY_WITH_UNIT}$", "", name)
    name = re.sub(rf"\s+{_NUM}$", "", name)

    # 去掉“适量/少许/一些”
    name = re.sub(r"^(适量|少许|一些)\s*", "", name)
    name = re.sub(r"\s*(适量|少许|一些)$", "", name)
    name = name.strip()

    return _SYNONYMS.get(name, name)
