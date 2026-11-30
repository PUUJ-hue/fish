"""按视频、池塘或拍摄批次整组划分，并检查跨集合泄漏。

同一段视频的相邻帧长得很像，随机按帧拆分会让验证集指标虚高。
这里的划分单位永远是整组，而且划分完还要再查一遍有没有组重复。
"""

from __future__ import annotations

import random
from typing import Any, Iterable, Sequence

SPLITS = ("train", "val", "test")


def split_groups(
    groups: Iterable[str],
    ratios: tuple[float, float, float] = (0.7, 0.15, 0.15),
    seed: int = 0,
) -> dict[str, list[str]]:
    if len(ratios) != 3:
        raise ValueError("ratios 必须是 (train, val, test) 三个值的比例")
    if any(r < 0 for r in ratios):
        raise ValueError("ratios 不能为负")
    if sum(ratios) <= 0:
        raise ValueError("ratios 之和必须为正")
    unique = sorted(set(groups))
    if not unique:
        raise ValueError("没有可划分的分组")
    rng = random.Random(seed)
    rng.shuffle(unique)
    total = len(unique)
    if total < 3:
        return {"train": unique, "val": [], "test": []}
    total_ratio = sum(ratios)
    n_train = max(1, min(total - 2, int(round(total * ratios[0] / total_ratio))))
    n_val = max(1, min(total - n_train - 1, int(round(total * ratios[1] / total_ratio))))
    return {
        "train": unique[:n_train],
        "val": unique[n_train : n_train + n_val],
        "test": unique[n_train + n_val :],
    }


def assign_frames(
    frames: Sequence[dict[str, Any]],
    groups: Sequence[str],
    group_key: str = "videoId",
) -> list[dict[str, Any]]:
    keep = set(groups)
    return [frame for frame in frames if str(frame.get(group_key)) in keep]


def split_frames(
    frames: Sequence[dict[str, Any]],
    group_key: str = "videoId",
    ratios: tuple[float, float, float] = (0.7, 0.15, 0.15),
    seed: int = 0,
) -> dict[str, list[dict[str, Any]]]:
    assignment = split_groups((str(f[group_key]) for f in frames), ratios, seed)
    return {split: assign_frames(frames, assignment[split], group_key) for split in SPLITS}


def find_leaks(
    split_frames_map: dict[str, Sequence[dict[str, Any]]],
    group_key: str = "videoId",
) -> list[str]:
    """返回跨集合重复的分组；空列表表示没有泄漏。"""
    owners: dict[str, set[str]] = {}
    for split, frames in split_frames_map.items():
        for frame in frames:
            owners.setdefault(str(frame.get(group_key)), set()).add(split)
    return [
        f"{group_key}={group} 同时出现在 {sorted(splits)}"
        for group, splits in sorted(owners.items())
        if len(splits) > 1
    ]


def check_splits(
    split_frames_map: dict[str, Sequence[dict[str, Any]]],
    group_key: str = "videoId",
) -> None:
    leaks = find_leaks(split_frames_map, group_key)
    if leaks:
        raise ValueError(
            "数据划分存在泄漏，请按视频/池塘/批次重新划分：\n- " + "\n- ".join(leaks)
        )
