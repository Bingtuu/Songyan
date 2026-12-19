"""Review 专名启发式噪音过滤（task 273）。

潮信第 1 章 dogfood 记录：review 报出的「未登记专名」多为
「一下/一个/不是/六小时十」类碎片，真专名被淹没。
本切片只锁只读过滤：碎片不进列表，实验记录中的真专名仍可见。
"""

from __future__ import annotations

from songyan.plan_checks.proper_noun_check import check_proper_nouns

_RECORDED_NOISE = ("一下", "一个", "不是", "六小时十")
_RECORDED_NAMES = ("乔迟", "望舒站", "司辰", "渊穹", "汇昌", "老白", "蜃港市")

# 噪音样本各出现 ≥3 次；上下文错开，避免只剩更长碎片而测不到记录中的短碎片。
_NOISE_TEXT = """
并不是这样。他停了一下。桌上有一个杯子。六小时十分钟过去了。
也不是那样。他顿了一下。角落有一个影子。六小时十分钟后潮水会来。
这不是结束。他笑了一下。手里有一个铜片。六小时十分钟足够离开。
从不是偶然。他看了一下。门口有一个箱子。六小时十分钟仍未结束。
"""

# 真专名在不同上下文中各出现 ≥3 次，避免被同一条长 n-gram 吸收。
_NAME_TEXT = """
乔迟推开门。望舒站的灯还亮着。司辰没有回答。渊穹悬在远处。
汇昌的记录还在。老白靠着墙。蜃港市开始下雨。
乔迟没有回头。望舒站外风很大。司辰又问了一次。渊穹的光暗了一瞬。
汇昌仍旧沉默。老白把烟掐灭。蜃港市的潮声更近。
乔迟听见钟声。望舒站的广播响了。司辰报出坐标。渊穹裂开一道缝。
汇昌写下时间。老白抬起头。蜃港市陷入安静。
"""

_MIXED_TEXT = _NOISE_TEXT + _NAME_TEXT


def _cjk_names(text: str) -> set[str]:
    hits = check_proper_nouns(text, chapter=1, registered=frozenset())
    return {hit.name for hit in hits if hit.kind == "cjk"}


def test_recorded_noise_fragments_are_filtered() -> None:
    """潮信记录中的碎片「一下/一个/不是/六小时十」不再进入未登记专名。"""
    names = _cjk_names(_NOISE_TEXT)
    for fragment in _RECORDED_NOISE:
        assert fragment not in names
    # 长词吸收后不应漏出更短切片。
    assert "六小" not in names
    assert "有一" not in names
    assert "有一个" not in names


def test_recorded_proper_nouns_are_preserved() -> None:
    """实验记录中的真专名在 ≥3 次出现后仍进入 review 专名列表。"""
    names = _cjk_names(_NAME_TEXT)
    missing = [name for name in _RECORDED_NAMES if name not in names]
    assert missing == []


def test_noise_does_not_bury_recorded_proper_nouns() -> None:
    """同一段正文里，记录中的碎片被滤掉，真专名仍可见。"""
    names = _cjk_names(_MIXED_TEXT)
    for fragment in _RECORDED_NOISE:
        assert fragment not in names
    assert "六小" not in names
    assert "有一" not in names
    missing = [name for name in _RECORDED_NAMES if name not in names]
    assert missing == []


def test_existing_cjk_proper_noun_still_hits_after_filter() -> None:
    """既有夹具专名「黑潮会馆」不被新过滤误伤。"""
    text = "黑潮会馆亮着灯。\n他离开黑潮会馆。\n黑潮会馆在雨里。"
    names = _cjk_names(text)
    assert "黑潮会馆" in names
