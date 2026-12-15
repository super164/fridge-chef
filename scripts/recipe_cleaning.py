"""HowToCook 中可复用的纯文本、时间和用量解析规则。"""

import re
from math import ceil


def plain_text(text: str) -> str:
    """移除展示标记，保留链接文字、表格数据和正文。"""
    text = re.sub(r"!\[[^\]]*\]\((?:[^()\n]|\([^()\n]*\))*\)", "", text)
    text = re.sub(r"\[((?:[^\[\]\n]|\[[^\]]+\])+)\]\((?:[^()\n]|\([^()\n]*\))*\)", r"\1", text)
    text = text.replace("**", "").replace("__", "").replace(chr(96), "")
    text = re.sub(r"(?<![0-9份数])\*([^\s*\n][^*\n]*?)\*", r"\1", text)
    text = re.sub(r"（如[下上]?图[\d,，、 ]*）", "", text)
    return re.sub(r"^>\s*", "", text.strip())


def clean_section(text: str) -> str:
    # 用整行匹配，避免误删普通菜谱中包含“贡献”“本指南”的句子。
    text = re.sub(r"(?m)^[ \t]*(?:[-*+]\s+)?如果您遵循本指南的制作流程.*?请提出\s*Issue\s*或\s*Pull request\s*[。.]?[ \t]*$",
                  "", text, flags=re.I)
    text = re.sub(r"(?ms)^[ \t]*\x60{3}.*?^[ \t]*\x60{3}[ \t]*$", "", text)
    return text


_CN = "零一二三四五六七八九"
_NUMBER = r"(?:\d+(?:\.\d+)?|[零一二两三四五六七八九十]+)"
_DURATION = re.compile(
    rf"(?<![几数])(?:(?P<h>{_NUMBER})个?(?P<half>半)?小时"
    rf"(?:(?P<m>{_NUMBER})分钟|(?P<after>半))?"
    rf"|(?P<unit>半个?小时|一刻钟|三刻钟)|(?P<minutes>{_NUMBER})分钟)"
)


def _number(token: str) -> float:
    if token[0].isdigit():
        return float(token)
    token = token.replace("两", "二")
    left, sep, right = token.partition("十")
    if sep:
        return 10 * _CN.index(left or "一") + _CN.index(right or "零")
    if len(token) != 1:
        raise ValueError(token)
    return _CN.index(token)


def parse_minutes(description: str) -> int | None:
    """时长取区间上限。多个时间优先采用总耗时，无法判断时保留未知。"""
    text = re.sub(r"\s+", "", description)
    if re.search(r"提前腌晒.+天|再浸泡过夜|除去浸泡", text):
        return None
    text = re.sub(rf"{_NUMBER}(?:分钟|个?小时)?[-–—~～至到](?={_NUMBER}(?:分钟|个?小时))", "", text)
    times = []
    for match in _DURATION.finditer(text):
        try:
            h, m = match["h"], match["m"] or match["minutes"]
            minutes = 60 * _number(h) if h else 0
            minutes += _number(m) if m else 0
        except ValueError:
            continue
        if match["half"] or match["after"]:
            minutes += 30
        if match["unit"]:
            minutes = {"一刻钟": 15, "三刻钟": 45}.get(match["unit"], 30)
        prefix = text[:match.start()]
        if minutes > 0:
            times.append((prefix, ceil(minutes)))
    if len(times) == 2 and re.search(r"(另需|再冷藏|再冷冻|提前浸泡)[^，。]*$", times[1][0]):
        return sum(value for _, value in times)
    for prefix, value in reversed(times):
        if re.search(r"(?:总耗时|总时长|整体制作|总共|总计|共需|共约|整体耗时|全程|加上[^，。]*共|从.{1,10}到.{1,8})[^，。；（）]{0,7}$", prefix):
            return value
    if len(times) == 1:
        return times[0][1]
    return None


# 保留范围及公式，避免在没有份数上下文时做数值换算。
_QUANTITY = (
    r"(?:约|大约)?\s*(?:\d+(?:[./]\d+)?(?:\s*[-~～至到–]\s*\d+(?:[./]\d+)?)?"
    r"|[一二两三四五六七八九十半]+)\s*(?:小|大)?"
    r"(?:千克|毫升|公斤|汤匙|茶匙|kg|ml|g|克|斤|两|升|个|头|根|枚|把|片|瓣|块|勺|碗|杯|条|颗|袋|包|瓶|棵|张|粒|段|朵|只|盒|份)"
)
_PREFIX = re.compile(rf"^({_QUANTITY})\s*(.+)$", re.I)
_SUFFIX = re.compile(rf"^(.+?)\s*(?:[：:]\s*)?({_QUANTITY}|适量|少许)$", re.I)


def separate_amount(item: str) -> tuple[str, str]:
    combined = re.fullmatch(rf"(.+?)\s*({_QUANTITY}\s*\+\s*{_QUANTITY})", item, re.I)
    if combined:
        return combined[1].strip(), combined[2]
    choices = re.fullmatch(rf"(.+?)\s*({_QUANTITY})\s*/\s*(.+?)\s*({_QUANTITY})", item, re.I)
    if choices:
        return f"{choices[1]}或{choices[3]}", f"{choices[2]}或{choices[4]}"
    match = _PREFIX.fullmatch(item)
    if match:
        return match[2].strip(), match[1].strip()
    match = _SUFFIX.fullmatch(item)
    if match:
        return match[1].strip(), match[2].strip()
    return item, ""


def amount_entries(item: str) -> list[str]:
    """两项均有独立数量时才拆开，保留公式和括号内说明。"""
    parts = split_ingredients(item)
    if len(parts) > 1 and all(re.fullmatch(rf".{{1,10}}?\s*{_QUANTITY}", x, re.I) for x in parts):
        return parts
    return [item]


def parse_amounts(text: str) -> dict[str, str]:
    """用量按原文保存，包括比例、单位和份数公式，无法可靠对应时留空。"""
    amounts = {}
    table_header = []
    for line in text.splitlines():
        item = plain_text(re.sub(r"^(?:[+*-]|\d+\.)\s+", "", line.strip()))
        if item.startswith("|"):
            cells = [s.strip() for s in item.strip("|").split("|")]
            if cells[0] == "原料":
                table_header = cells[1:]
            elif table_header and len(cells) == len(table_header) + 1 and not re.fullmatch(r"[: -]+", cells[0]):
                if table_header == ["数量", "单位"]:
                    amounts[cells[0]] = " ".join(cells[1:])
                else:
                    amounts[cells[0]] = "；".join(
                        f"{header}：{cell}" for header, cell in zip(table_header, cells[1:])
                    )
            continue

        table_header = []
        item = re.sub(r"[\U0001F300-\U0001FAFF]", "", item).strip()
        item = re.sub(r"的?用量(?:通常来说)?为\s*|的数量\s*=\s*|量\s*=\s*", "=", item)
        item = re.sub(rf"[（(]({_QUANTITY})[）)]$", r" \1", item)
        formula = re.fullmatch(r"(.+?)\s*（(?:可选，)?(份数.+)）", item)
        if formula:
            amounts[formula[1]] = formula[2].replace(r"\*", "*")
            continue
        for entry in amount_entries(item):
            prefix = _PREFIX.fullmatch(entry)
            if prefix:
                value, name = prefix.groups()
                split = re.fullmatch(r"([^（(*]+?)\s*([（(*].+)", name)
                if split:
                    name, extra = split.groups()
                    value += " " + extra
            else:
                match = re.match(r"^([^=：:]{1,30}?)\s*[=：:]\s*(.+)$", entry)
                if match and ("=" in entry or re.match(rf"{_QUANTITY}|适量|少许", match[2], re.I)):
                    name, value = match.groups()
                else:
                    match = re.match(rf"^(.+?)\s*({_QUANTITY}.*|适量|少许)$", entry, re.I)
                    if not match:
                        continue
                    name, value = match.groups()
            if name and value:
                amounts.setdefault(name.strip(), value.strip())
    return amounts


def split_ingredients(text: str) -> list[str]:
    """只在括号外拆列举，保留说明中的标点和“或”表示的选择关系。"""
    if re.match(r"^带[^，、]{1,3}、", text):
        return [text]
    parts = []
    depth = start = 0
    for pos, char in enumerate(text):
        if char in "（(":
            depth += 1
        elif char in "）)":
            depth = max(0, depth - 1)
        elif depth == 0 and (char in "、，,；;" or
                             (char == "+" and not text[pos+1:].lstrip()[:1].isdigit())):
            parts.append(text[start:pos].strip())
            start = pos + 1
    parts.append(text[start:].strip())
    return [part for part in parts if part]
