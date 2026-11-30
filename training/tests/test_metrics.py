"""检测指标：IoU、匹配、AP、场景分层和死鱼误报漏报。"""

from __future__ import annotations

import pytest

from fish_train.metrics.detection import (
    average_precision,
    evaluate,
    format_summary,
    iou_xyxy,
    match_boxes,
)


def ground_truth(image_id, box, health="LIVE", scene=None):
    return {
        "imageId": image_id,
        "scene": scene or [],
        "boxes": [{"xyxy": box, "class": "fish", "health": health}],
    }


def prediction(image_id, box, score, health="LIVE"):
    return {
        "imageId": image_id,
        "boxes": [{"xyxy": box, "class": "fish", "score": score, "health": health}],
    }


def test_iou_identical_boxes():
    assert iou_xyxy([0, 0, 10, 10], [0, 0, 10, 10]) == pytest.approx(1.0)


def test_iou_disjoint_boxes():
    assert iou_xyxy([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0


def test_iou_half_shift():
    assert iou_xyxy([0, 0, 10, 10], [5, 0, 15, 10]) == pytest.approx(1 / 3)


def test_match_boxes_takes_best_overlap_and_marks_duplicate():
    predictions = [
        {"xyxy": [0, 0, 10, 10], "score": 0.9},
        {"xyxy": [0, 0, 10, 10], "score": 0.8},
    ]
    result = match_boxes(predictions, [[0, 0, 10, 10]], 0.5)
    assert result["pairs"] == [(0, 0)]
    assert result["unmatchedPredictions"] == [1]
    assert result["unmatchedGroundTruths"] == []


def test_average_precision_perfect():
    assert average_precision([(0.9, 1), (0.8, 1)], 2) == pytest.approx(1.0)


def test_average_precision_without_ground_truth_is_none():
    assert average_precision([], 0) is None


def test_average_precision_penalises_early_false_positive():
    assert average_precision([(0.9, 0), (0.8, 1)], 1) == pytest.approx(0.5)


def test_evaluate_perfect_detection_gives_map_one():
    ground_truths = [ground_truth("a", [0, 0, 10, 10]), ground_truth("b", [20, 20, 40, 40])]
    predictions = [prediction("a", [0, 0, 10, 10], 0.95), prediction("b", [20, 20, 40, 40], 0.9)]
    result = evaluate(predictions, ground_truths, ["fish"], iou_thresholds=(0.5,))
    assert result["map"]["map@0.50"] == pytest.approx(1.0)
    assert result["classes"]["fish"]["recall"] == pytest.approx(1.0)
    assert result["health"]["missedDead"] == 0
    assert result["health"]["falseDead"] == 0


def test_evaluate_counts_missed_dead_fish():
    ground_truths = [ground_truth("a", [0, 0, 10, 10], health="SUSPECTED_DEAD")]
    predictions = [prediction("a", [0, 0, 10, 10], 0.9, health="LIVE")]
    result = evaluate(predictions, ground_truths, ["fish"], iou_thresholds=(0.5,))
    assert result["health"]["missedDead"] == 1
    assert result["health"]["falseDead"] == 0


def test_evaluate_counts_false_dead_alarm():
    ground_truths = [ground_truth("a", [0, 0, 10, 10], health="LIVE")]
    predictions = [prediction("a", [0, 0, 10, 10], 0.9, health="SUSPECTED_DEAD")]
    result = evaluate(predictions, ground_truths, ["fish"], iou_thresholds=(0.5,))
    assert result["health"]["missedDead"] == 0
    assert result["health"]["falseDead"] == 1


def test_evaluate_without_health_attribute_reports_null():
    ground_truths = [
        {"imageId": "a", "boxes": [{"xyxy": [0, 0, 10, 10], "class": "fish"}]}
    ]
    predictions = [
        {"imageId": "a", "boxes": [{"xyxy": [0, 0, 10, 10], "class": "fish", "score": 0.9}]}
    ]
    result = evaluate(predictions, ground_truths, ["fish"], iou_thresholds=(0.5,))
    assert result["health"] == {
        "supported": False,
        "checked": 0,
        "missedDead": None,
        "falseDead": None,
    }


def test_evaluate_breaks_down_by_scene():
    ground_truths = [
        ground_truth("a", [0, 0, 10, 10], scene=["low_light"]),
        ground_truth("b", [20, 20, 40, 40], scene=["reflection"]),
    ]
    predictions = [
        prediction("a", [0, 0, 10, 10], 0.95),
        prediction("b", [0, 0, 5, 5], 0.4),
    ]
    result = evaluate(predictions, ground_truths, ["fish"], iou_thresholds=(0.5,))
    assert result["scenes"]["low_light"]["map50"] == pytest.approx(1.0)
    assert result["scenes"]["reflection"]["map50"] == pytest.approx(0.0)


def test_class_without_ground_truth_is_null_not_zero():
    ground_truths = [ground_truth("a", [0, 0, 10, 10])]
    predictions = [prediction("a", [0, 0, 10, 10], 0.9)]
    result = evaluate(
        predictions, ground_truths, ["fish", "shrimp"], iou_thresholds=(0.5,)
    )
    assert result["classes"]["shrimp"]["ap@0.50"] is None


def test_format_summary_is_single_line():
    ground_truths = [ground_truth("a", [0, 0, 10, 10])]
    predictions = [prediction("a", [0, 0, 10, 10], 0.9)]
    summary = format_summary(
        evaluate(predictions, ground_truths, ["fish"], iou_thresholds=(0.5,))
    )
    assert "\n" not in summary
    assert "map@0.50=1.0000" in summary
