"""检测类别与健康状态字典。

检测类别由配置 ``data.classes`` 声明，运行时按列表顺序编号 1..N，0 留给背景。
健康状态固定为三种，口径见 ``docs/datasets/dead-fish-dataset-selection.md``：
静止、遮挡、轨迹过短或标注人无法确认的样本只能进 ``UNCERTAIN``，
不能直接标成 ``SUSPECTED_DEAD``，也不能强行并入 ``LIVE``。
"""

from __future__ import annotations

HEALTH_STATES: tuple[str, ...] = ("LIVE", "SUSPECTED_DEAD", "UNCERTAIN")
HEALTH_INDEX: dict[str, int] = {name: i for i, name in enumerate(HEALTH_STATES)}
DEAD_LIKE_STATES: frozenset[str] = frozenset({"SUSPECTED_DEAD"})
UNCERTAIN_INDEX = HEALTH_INDEX["UNCERTAIN"]


def health_index(name: str) -> int:
    try:
        return HEALTH_INDEX[name]
    except KeyError:
        raise ValueError(
            f"未知健康状态 {name!r}，只能是 {list(HEALTH_STATES)}"
        ) from None


def class_index(classes: list[str], name: str) -> int:
    """检测模型的标签从 1 开始，0 是背景。"""
    try:
        return classes.index(name) + 1
    except ValueError:
        raise ValueError(f"未知类别 {name!r}，配置里的类别是 {classes}") from None
