"""检测指标。纯 Python 实现，不依赖 torch，便于在没有 GPU 的机器上回归。

口径：

- 单图内按置信度从高到低贪心匹配，IoU 达到阈值算命中，一个 GT 只能被匹配一次。
- AP 用全点插值；mAP 只在有 GT 的类别上取平均，没有 GT 的类别记为空值而不是 0。
- precision/recall 固定在 ``conf_threshold`` 下报告，阈值写进结果字典。
- 死鱼误报/漏报按健康状态属性统计；预测里没有健康状态时返回 ``null``，
  不把没算过的指标写成 0。
"""

from __future__ import annotations

from typing import Any, Iterable, Sequence

from ..labels import DEAD_LIKE_STATES

EVAL_SCHEMA_VERSION = "eval-1.0"


def iou_xyxy(first: Sequence[float], second: Sequence[float]) -> float:
    ax1, ay1, ax2, ay2 = first
    bx1, by1, bx2, by2 = second
    intersection_w = min(ax2, bx2) - max(ax1, bx1)
    intersection_h = min(ay2, by2) - max(ay1, by1)
    if intersection_w <= 0 or intersection_h <= 0:
        return 0.0
    intersection = intersection_w * intersection_h
    area_first = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_second = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_first + area_second - intersection
    return intersection / union if union > 0 else 0.0


def match_boxes(
    predictions: Sequence[dict[str, Any]],
    ground_truths: Sequence[Sequence[float]],
    iou_threshold: float,
) -> dict[str, Any]:
    """``predictions`` 必须已按置信度降序；``ground_truths`` 是 xyxy 列表。"""
    used = [False] * len(ground_truths)
    pairs: list[tuple[int, int]] = []
    for prediction_index, prediction in enumerate(predictions):
        box = prediction["xyxy"]
        best_iou = -1.0
        best_index = -1
        for truth_index, truth in enumerate(ground_truths):
            if used[truth_index]:
                continue
            value = iou_xyxy(box, truth)
            if value > best_iou:
                best_iou = value
                best_index = truth_index
        if best_index >= 0 and best_iou >= iou_threshold:
            used[best_index] = True
            pairs.append((prediction_index, best_index))
    matched = {prediction_index for prediction_index, _ in pairs}
    return {
        "pairs": pairs,
        "unmatchedPredictions": [
            index for index in range(len(predictions)) if index not in matched
        ],
        "unmatchedGroundTruths": [
            index for index, hit in enumerate(used) if not hit
        ],
    }


def average_precision(records: Sequence[tuple[float, int]], num_gt: int) -> float | None:
    """``records`` 是按置信度降序的 (score, is_tp)，全点插值。"""
    if num_gt == 0:
        return None
    if not records:
        return 0.0
    true_positive = 0
    false_positive = 0
    precisions: list[float] = []
    recalls: list[float] = []
    for _, is_tp in records:
        true_positive += is_tp
        false_positive += 1 - is_tp
        precisions.append(true_positive / (true_positive + false_positive))
        recalls.append(true_positive / num_gt)
    envelope_recall = [0.0, *recalls, 1.0]
    envelope_precision = [0.0, *precisions, 0.0]
    for index in range(len(envelope_precision) - 2, -1, -1):
        envelope_precision[index] = max(
            envelope_precision[index], envelope_precision[index + 1]
        )
    return sum(
        (envelope_recall[index + 1] - envelope_recall[index])
        * envelope_precision[index + 1]
        for index in range(len(envelope_recall) - 1)
    )


def _collect_records(
    predictions: Sequence[dict[str, Any]],
    ground_truths_by_image: dict[str, Sequence[dict[str, Any]]],
    class_name: str,
    iou_threshold: float,
    allowed_images: set[str] | None = None,
) -> tuple[list[tuple[float, int]], int]:
    records: list[tuple[float, int]] = []
    num_gt = 0
    for prediction in predictions:
        image_id = prediction["imageId"]
        if allowed_images is not None and image_id not in allowed_images:
            continue
        ground_truths = [
            box
            for box in ground_truths_by_image.get(image_id, ())
            if box["class"] == class_name
        ]
        num_gt += len(ground_truths)
        boxes = sorted(
            (box for box in prediction["boxes"] if box["class"] == class_name),
            key=lambda box: box["score"],
            reverse=True,
        )
        result = match_boxes(boxes, [truth["xyxy"] for truth in ground_truths], iou_threshold)
        hits = {prediction_index for prediction_index, _ in result["pairs"]}
        for box_index, box in enumerate(boxes):
            records.append((float(box["score"]), 1 if box_index in hits else 0))
    records.sort(key=lambda record: record[0], reverse=True)
    return records, num_gt


def _pr_at(
    records: Sequence[tuple[float, int]], num_gt: int, conf_threshold: float
) -> dict[str, Any]:
    if num_gt == 0:
        return {"precision": None, "recall": None, "f1": None, "selected": 0}
    selected = [record for record in records if record[0] >= conf_threshold]
    true_positive = sum(is_tp for _, is_tp in selected)
    precision = true_positive / len(selected) if selected else 0.0
    recall = true_positive / num_gt
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "selected": len(selected),
    }


def _mean(values: Iterable[float | None]) -> float | None:
    numbers = [value for value in values if value is not None]
    return sum(numbers) / len(numbers) if numbers else None


def _health_errors(
    predictions: Sequence[dict[str, Any]],
    ground_truths_by_image: dict[str, Sequence[dict[str, Any]]],
    iou_threshold: float,
    conf_threshold: float,
) -> dict[str, Any]:
    supported = any(
        "health" in box for prediction in predictions for box in prediction["boxes"]
    )
    if not supported:
        return {"supported": False, "checked": 0, "missedDead": None, "falseDead": None}
    checked = missed = false_alarm = 0
    for prediction in predictions:
        truth_boxes = [
            box for box in ground_truths_by_image.get(prediction["imageId"], ()) if "health" in box
        ]
        predicted_boxes = [
            box
            for box in prediction["boxes"]
            if "health" in box and box["score"] >= conf_threshold
        ]
        predicted_boxes.sort(key=lambda box: box["score"], reverse=True)
        matched = match_boxes(
            predicted_boxes, [box["xyxy"] for box in truth_boxes], iou_threshold
        )
        for prediction_index, truth_index in matched["pairs"]:
            truth_dead = truth_boxes[truth_index]["health"] in DEAD_LIKE_STATES
            predicted_dead = predicted_boxes[prediction_index]["health"] in DEAD_LIKE_STATES
            checked += 1
            if truth_dead and not predicted_dead:
                missed += 1
            elif predicted_dead and not truth_dead:
                false_alarm += 1
    return {
        "supported": True,
        "checked": checked,
        "missedDead": missed,
        "falseDead": false_alarm,
    }


def evaluate(
    predictions: Sequence[dict[str, Any]],
    ground_truths: Sequence[dict[str, Any]],
    classes: Sequence[str],
    iou_thresholds: Sequence[float] = (0.5, 0.75),
    conf_threshold: float = 0.5,
) -> dict[str, Any]:
    ground_truths_by_image = {
        truth["imageId"]: list(truth["boxes"]) for truth in ground_truths
    }
    scene_index: dict[str, set[str]] = {}
    for truth in ground_truths:
        for scene in truth.get("scene") or []:
            scene_index.setdefault(str(scene), set()).add(truth["imageId"])

    class_results: dict[str, Any] = {}
    for class_name in classes:
        entry: dict[str, Any] = {}
        ground_truth_count = 0
        for iou_threshold in iou_thresholds:
            records, num_gt = _collect_records(
                predictions, ground_truths_by_image, class_name, iou_threshold
            )
            ground_truth_count = max(ground_truth_count, num_gt)
            entry[f"ap@{iou_threshold:.2f}"] = average_precision(records, num_gt)
            if abs(iou_threshold - 0.5) < 1e-9:
                entry.update(_pr_at(records, num_gt, conf_threshold))
        entry["groundTruth"] = ground_truth_count
        class_results[class_name] = entry

    map_per_threshold = {
        f"map@{iou_threshold:.2f}": _mean(
            class_results[class_name][f"ap@{iou_threshold:.2f}"] for class_name in classes
        )
        for iou_threshold in iou_thresholds
    }

    scenes: dict[str, Any] = {}
    for scene, image_ids in sorted(scene_index.items()):
        scene_classes: dict[str, Any] = {}
        for class_name in classes:
            records, num_gt = _collect_records(
                predictions, ground_truths_by_image, class_name, 0.5, image_ids
            )
            if num_gt == 0:
                continue
            scene_classes[class_name] = {
                "groundTruth": num_gt,
                "ap50": average_precision(records, num_gt),
                **_pr_at(records, num_gt, conf_threshold),
            }
        scenes[scene] = {
            "iou": 0.5,
            "images": len(image_ids),
            "classes": scene_classes,
            "map50": _mean(entry["ap50"] for entry in scene_classes.values()),
        }

    total_boxes = sum(len(truth["boxes"]) for truth in ground_truths)
    predicted_boxes = sum(len(prediction["boxes"]) for prediction in predictions)
    return {
        "schemaVersion": EVAL_SCHEMA_VERSION,
        "confThreshold": conf_threshold,
        "iouThresholds": list(iou_thresholds),
        "images": len(ground_truths),
        "groundTruthBoxes": total_boxes,
        "predictedBoxes": predicted_boxes,
        "classes": class_results,
        "map": map_per_threshold,
        "mapMean": _mean(map_per_threshold.values()),
        "scenes": scenes,
        "health": _health_errors(
            predictions, ground_truths_by_image, 0.5, conf_threshold
        ),
    }


def format_summary(result: dict[str, Any]) -> str:
    """给命令行看的一行摘要，完整数值始终以 JSON 为准。"""
    def show(value: float | None) -> str:
        return "n/a" if value is None else f"{value:.4f}"

    parts = [
        f"images={result['images']}",
        f"gt={result['groundTruthBoxes']}",
        f"pred={result['predictedBoxes']}",
    ]
    for key, value in result["map"].items():
        parts.append(f"{key}={show(value)}")
    health = result["health"]
    if health["supported"]:
        parts.append(
            f"deadMissed={health['missedDead']} deadFalse={health['falseDead']}"
        )
    else:
        parts.append("health=n/a")
    return " ".join(parts)
