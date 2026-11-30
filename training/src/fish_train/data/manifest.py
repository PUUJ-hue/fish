"""manifest 读取、校验和统计。

manifest 是 JSONL，一行一帧，字段定义见 ``training/README.md``。
校验失败直接报错：跳过坏样本会让“数据集版本”变成无法复现的说法。
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Sequence

from ..labels import HEALTH_STATES

FRAME_REQUIRED = ("frameId", "videoId", "imagePath", "width", "height", "boxes")
BOX_REQUIRED = ("xyxy", "class")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def read_manifest(path: str | Path) -> list[dict[str, Any]]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"manifest 不存在：{source}")
    frames: list[dict[str, Any]] = []
    with source.open(encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                frames.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{source}:{lineno} 不是合法 JSON：{exc}") from None
    if not frames:
        raise ValueError(f"{source}：没有任何样本")
    return frames


def write_manifest(frames: Sequence[dict[str, Any]], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for frame in frames:
            handle.write(json.dumps(frame, ensure_ascii=False, sort_keys=True))
            handle.write("\n")
    return target


def validate_frames(
    frames: Sequence[dict[str, Any]], classes: Iterable[str]
) -> list[str]:
    known_classes = set(classes)
    errors: list[str] = []
    seen_frames: set[str] = set()
    for index, frame in enumerate(frames):
        where = f"第 {index + 1} 条"
        if not isinstance(frame, dict):
            errors.append(f"{where} 不是对象")
            continue
        missing = [key for key in FRAME_REQUIRED if key not in frame]
        if missing:
            errors.append(f"{where} 缺字段 {missing}")
            continue
        frame_id = frame["frameId"]
        if not isinstance(frame_id, str) or not frame_id:
            errors.append(f"{where} frameId 必须是非空字符串")
        elif frame_id in seen_frames:
            errors.append(f"{where} frameId 重复：{frame_id}")
        else:
            seen_frames.add(frame_id)
        width, height = frame["width"], frame["height"]
        if not _is_number(width) or not _is_number(height) or width <= 0 or height <= 0:
            errors.append(f"{where} width/height 必须是正数")
            continue
        boxes = frame["boxes"]
        if not isinstance(boxes, list):
            errors.append(f"{where} boxes 必须是数组")
            continue
        for box_index, box in enumerate(boxes):
            box_where = f"{where} boxes[{box_index}]"
            if not isinstance(box, dict):
                errors.append(f"{box_where} 不是对象")
                continue
            missing_box = [key for key in BOX_REQUIRED if key not in box]
            if missing_box:
                errors.append(f"{box_where} 缺字段 {missing_box}")
                continue
            xyxy = box["xyxy"]
            if not isinstance(xyxy, (list, tuple)) or len(xyxy) != 4:
                errors.append(f"{box_where} xyxy 必须是 4 个数字")
                continue
            if not all(_is_number(value) for value in xyxy):
                errors.append(f"{box_where} xyxy 含非数字")
                continue
            x1, y1, x2, y2 = xyxy
            if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
                errors.append(
                    f"{box_where} 框越界或宽高非正：{xyxy}，图像 {width}x{height}"
                )
            if box["class"] not in known_classes:
                errors.append(
                    f"{box_where} 未知类别 {box['class']!r}，配置里的类别是 {sorted(known_classes)}"
                )
            if "health" in box and box["health"] not in HEALTH_STATES:
                errors.append(
                    f"{box_where} 未知健康状态 {box['health']!r}，只能是 {list(HEALTH_STATES)}"
                )
            occluded = box.get("occluded", 0.0)
            if not _is_number(occluded) or not 0 <= occluded <= 1:
                errors.append(f"{box_where} occluded 必须在 [0, 1] 内")
    return errors


def dataset_stats(
    frames: Sequence[dict[str, Any]], group_key: str = "videoId"
) -> dict[str, Any]:
    classes: Counter[str] = Counter()
    health: Counter[str] = Counter()
    scenes: Counter[str] = Counter()
    groups: Counter[str] = Counter()
    frames_with_boxes = 0
    total_boxes = 0
    for frame in frames:
        groups[str(frame.get(group_key, "?"))] += 1
        for scene in frame.get("scene") or []:
            scenes[str(scene)] += 1
        boxes = frame.get("boxes") or []
        if boxes:
            frames_with_boxes += 1
        total_boxes += len(boxes)
        for box in boxes:
            classes[str(box.get("class"))] += 1
            health[str(box.get("health") or "UNLABELED")] += 1
    return {
        "frames": len(frames),
        "framesWithBoxes": frames_with_boxes,
        "boxes": total_boxes,
        "groups": len(groups),
        "byGroup": dict(sorted(groups.items())),
        "byClass": dict(sorted(classes.items())),
        "byHealth": dict(sorted(health.items())),
        "byScene": dict(sorted(scenes.items())),
    }
