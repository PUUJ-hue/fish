"""评估结果归一化和 results.csv 解析。"""

from __future__ import annotations

from types import SimpleNamespace

from fish_train.engine.evaluate import normalize_metrics
from fish_train.engine.run import parse_results_csv


def metric(map50_95, map50, map75, maps, class_index):
    return SimpleNamespace(
        map=map50_95, map50=map50, map75=map75, maps=maps, ap_class_index=class_index,
        mp=0.8, mr=0.7,
    )


def test_segment_result_has_box_and_mask():
    metrics = SimpleNamespace(
        box=metric(0.31, 0.55, 0.34, [0.55, 0.40], [0, 1]),
        seg=metric(0.22, 0.41, 0.23, [0.41, 0.30], [0, 1]),
        names={0: "live_fish", 1: "dead_fish"},
        speed={"preprocess": 1.5, "inference": 8.0, "postprocess": 2.0},
    )
    result = normalize_metrics(metrics, task="segment", split="val")
    assert result["schemaVersion"] == "eval-2.0"
    assert result["box"]["map50"] == 0.55
    assert result["mask"]["map50"] == 0.41
    assert result["box"]["perClass"]["live_fish"] == 0.55
    assert result["box"]["perClass"]["dead_fish"] == 0.40
    assert result["speedMs"]["inference"] == 8.0


def test_detect_result_drops_mask():
    metrics = SimpleNamespace(
        box=metric(0.3, 0.5, 0.32, [0.5], [0]),
        seg=metric(0.2, 0.4, 0.2, [0.4], [0]),
        names={0: "live_fish"},
        speed={},
    )
    result = normalize_metrics(metrics, task="detect", split="val")
    assert result["mask"] is None


def test_missing_seg_block_is_null():
    metrics = SimpleNamespace(
        box=metric(0.3, 0.5, 0.3, [0.5], [0]), seg=None, names={0: "live_fish"}, speed={}
    )
    result = normalize_metrics(metrics, task="segment", split="val")
    assert result["mask"] is None


def test_per_class_falls_back_to_position():
    metrics = SimpleNamespace(
        box=metric(0.3, 0.5, 0.3, [0.5, 0.25], None),
        seg=None,
        names=["live_fish", "dead_fish"],
        speed={},
    )
    result = normalize_metrics(metrics, task="detect", split="val")
    assert result["box"]["perClass"] == {"live_fish": 0.5, "dead_fish": 0.25}


def test_parse_results_csv_handles_spaced_header(tmp_path):
    path = tmp_path / "results.csv"
    path.write_text(
        "epoch,   train/box_loss,  metrics/mAP50(B)\n1, 1.25, 0.42\n2, 0.90, 0.51\n",
        encoding="utf-8",
    )
    records = parse_results_csv(path)
    assert len(records) == 2
    assert records[0]["epoch"] == 1.0
    assert records[1]["metrics/mAP50(B)"] == 0.51


def test_parse_results_csv_keeps_empty_as_none(tmp_path):
    path = tmp_path / "results.csv"
    path.write_text("epoch, metrics/mAP50(B)\n1, \n", encoding="utf-8")
    assert parse_results_csv(path)[0]["metrics/mAP50(B)"] is None
