"""类别字典。

两类，顺序就是 YOLO 的类别 id，必须与 ``data.yaml`` 的 ``names`` 完全一致：

- ``live_fish``（id 0）：活鱼，做检测 + 分割。
- ``dead_fish``（id 1）：死鱼，只做检测，不输出掩码。

分割模型只在活鱼类上有掩码监督；死鱼框如果被喂给掩码分支，
属于没有监督过的输出，必须在使用侧抑制掉。
"""

from __future__ import annotations

CLASSES: tuple[str, ...] = ("live_fish", "dead_fish")
LIVE_INDEX = CLASSES.index("live_fish")
DEAD_INDEX = CLASSES.index("dead_fish")

# RAS-MortDB 原始标注的类别索引 → 我们的类别 id。
# 原数据集只有 README 里的 "Classes: Dead, Live"，包内没有 data.yaml，
# 0/1 的具体对应必须在训练前抽图核对，不能只按字母序假定。
RAS_MORTDB_SOURCE_TO_TARGET: dict[int, int] = {0: DEAD_INDEX, 1: LIVE_INDEX}


def class_index(name: str) -> int:
    try:
        return CLASSES.index(name)
    except ValueError:
        raise ValueError(f"未知类别 {name!r}，可用类别是 {list(CLASSES)}") from None
