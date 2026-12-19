"""M4 步 4 专名启发式（tech-m4 §4.4 / B8；tasks/241 钉死规格）。

纯函数，可判定规格：
- 拉丁候选 = 连续 A-Za-z 且首字母大写串（≥2 字符）
- CJK 候选 = 出现 ≥3 次的 2-4 字 n-gram，减虚词字表
- task 273：再减只读噪音（常见虚词短语 / 含虚词短语的碎片 / 数字时间碎片）
- 已登记集合由调用方组装（canon approved aliases ∪ 主角名 ∪ characters protagonist）
- 匹配 = 精确、大小写不敏感；命中 = info 级「未登记专名，考虑登记」，非错误
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Literal

from pydantic import BaseModel

from songyan.utils._helpers import locate_position

_LATIN_RUN = re.compile(r"[A-Za-z]+")
_CJK_RUN = re.compile(r"[一-鿿]+")

# 实现锁定的虚词小表（tasks/241）。
_STOP_CHARS = frozenset("的了吗呢吧啊哦嗯在与把被让向从和及或等")

# task 273：常见虚词 / 量词短语。整词命中，或作为 3-4 字碎片的子串时丢弃。
# 不把真专名（乔迟/望舒站/司辰/渊穹/汇昌/老白/蜃港市/黑潮会馆）收进此表。
_NOISE_PHRASES = frozenset(
    {
        "一下",
        "一个",
        "不是",
        "没有",
        "什么",
        "自己",
        "这个",
        "那个",
        "已经",
        "还是",
        "因为",
        "所以",
        "如果",
        "可以",
        "就是",
        "只是",
        "但是",
        "然后",
        "时候",
        "知道",
        "觉得",
        "起来",
        "下来",
        "出去",
        "回来",
        "过来",
        "进去",
        "出来",
        "不能",
        "不会",
        "不要",
        "这样",
        "那样",
        "这里",
        "那里",
        "现在",
        "怎么",
        "我们",
        "他们",
        "她们",
        "你们",
        "可是",
        "于是",
        "而且",
        "或者",
        "虽然",
        "不过",
        "那么",
        "这么",
        "一样",
        "一起",
        "一直",
        "一定",
        "一些",
        "一点",
        "一次",
        "有些",
        "所有",
        "其他",
        "之后",
        "之前",
        "以后",
        "以前",
        "开始",
        "继续",
        "突然",
        "忽然",
        "其实",
        "当然",
        "可能",
        "应该",
        "必须",
        "需要",
        "看着",
        "听到",
        "看见",
    }
)

_NUMERAL_CHARS = frozenset("零〇一二三四五六七八九十百千万两")
_TIME_UNITS = ("小时", "分钟", "秒钟", "点钟")
_TIME_MARK_CHARS = frozenset("时分秒点刻")

_MIN_LATIN_LEN = 2
_MIN_CJK_GRAM = 2
_MAX_CJK_GRAM = 4
_MIN_CJK_COUNT = 3

_DETAIL = "未登记专名，考虑登记"


class ProperNounHit(BaseModel):
    """一处未登记专名提示（info 级，非错误）。"""

    name: str
    kind: Literal["latin", "cjk"]
    location: str
    count: int
    detail: str = _DETAIL


def check_proper_nouns(
    chapter_text: str,
    *,
    chapter: int,
    registered: frozenset[str] | set[str],
) -> list[ProperNounHit]:
    """找出正文里未登记的专名候选；registered 匹配精确、大小写不敏感。"""
    registered_lower = {name.strip().lower() for name in registered if name and name.strip()}
    hits = _latin_hits(chapter_text, registered_lower)
    hits.extend(_cjk_hits(chapter_text, registered_lower))
    return hits


def _latin_hits(chapter_text: str, registered_lower: set[str]) -> list[ProperNounHit]:
    runs = [match.group(0) for match in _LATIN_RUN.finditer(chapter_text)]
    counts: Counter[str] = Counter(run.lower() for run in runs)
    hits: list[ProperNounHit] = []
    seen: set[str] = set()
    for run in runs:
        key = run.lower()
        if key in seen:
            continue
        seen.add(key)
        if len(run) < _MIN_LATIN_LEN or not run[0].isupper():
            continue
        if key in registered_lower:
            continue
        hits.append(
            ProperNounHit(
                name=run,
                kind="latin",
                location=locate_position(chapter_text, chapter_text.find(run)),
                count=counts[key],
            )
        )
    return hits


def _cjk_hits(chapter_text: str, registered_lower: set[str]) -> list[ProperNounHit]:
    counts: Counter[str] = Counter()
    for run in _CJK_RUN.findall(chapter_text):
        for size in range(_MIN_CJK_GRAM, _MAX_CJK_GRAM + 1):
            if len(run) < size:
                continue
            for start in range(len(run) - size + 1):
                counts[run[start : start + size]] += 1

    # 先按 241 口径去掉虚词字，再长词吸收；噪音短语留到吸收之后再丢，
    # 否则「六小时十」被滤掉后会漏出「六小」这类更短碎片。
    candidates = [
        (gram, count)
        for gram, count in counts.items()
        if count >= _MIN_CJK_COUNT and not (set(gram) & _STOP_CHARS)
    ]
    # 长词吸收其短子串候选，避免「黑潮会馆」与「黑潮」同时刷屏。
    kept: list[tuple[str, int]] = []
    for gram, count in sorted(candidates, key=lambda item: (-len(item[0]), item[0])):
        if any(gram in longer for longer, _ in kept):
            continue
        kept.append((gram, count))

    hits: list[ProperNounHit] = []
    for gram, count in sorted(kept, key=lambda item: (-len(item[0]), item[0])):
        if _is_cjk_noise(gram):
            continue
        if gram.lower() in registered_lower:
            continue
        hits.append(
            ProperNounHit(
                name=gram,
                kind="cjk",
                location=locate_position(chapter_text, chapter_text.find(gram)),
                count=count,
            )
        )
    return hits


def _is_cjk_noise(gram: str) -> bool:
    """只读噪音判定：虚词字、虚词短语、数字时间碎片。不查库、不改登记集。"""
    if set(gram) & _STOP_CHARS:
        return True
    if any(phrase in gram for phrase in _NOISE_PHRASES):
        return True
    if gram and all(char in _NUMERAL_CHARS for char in gram):
        return True
    if any(unit in gram for unit in _TIME_UNITS):
        return True
    has_numeral = any(char in _NUMERAL_CHARS for char in gram)
    has_time_mark = any(char in _TIME_MARK_CHARS for char in gram)
    return has_numeral and has_time_mark
