"""RAS-MortDB → YOLO 两类检测数据集的转换。"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from fish_train.datasets.ras_mortdb import convert_ras_mortdb


def make_source(root: Path) -> Path:
    """造一个最小的 RAS-MortDB 结构：train 两张、valid 一张、test 一张。"""
    layout = {
        "train": {
            "a_jpg.rf.aaa.jpg": "0 0.5 0.5 0.2 0.2\n1 0.3 0.3 0.1 0.1\n",
            "a_jpg.rf.bbb.jpg": "1 0.4 0.4 0.2 0.2\n",
            "c_jpg.rf.ccc.jpg": "",
        },
        "valid": {"d.jpg": "0 0.6 0.6 0.3 0.3\n"},
        "test": {"e.jpg": "1 0.7 0.7 0.2 0.2\n"},
    }
    for split, files in layout.items():
        image_dir = root / "dataset" / split / "images"
        label_dir = root / "dataset" / split / "labels"
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (image_dir / name).write_bytes(b"fake-image")
            (label_dir / f"{Path(name).stem}.txt").write_text(content, encoding="utf-8")
    return root


def test_reports_counts(tmp_path):
    source = make_source(tmp_path / "raw")
    report = convert_ras_mortdb(source, tmp_path / "out", link="copy")
    assert report.images == {"train": 3, "val": 1, "test": 1}
    # 原 0=Dead→dead_fish(1)，原 1=Live→live_fish(0)
    assert report.boxes_by_class["train"] == {"live_fish": 2, "dead_fish": 1}
    assert report.empty_labels["train"] == 1


def test_class_index_is_remapped(tmp_path):
    source = make_source(tmp_path / "raw")
    out = tmp_path / "out"
    convert_ras_mortdb(source, out, link="copy")
    lines = (out / "labels" / "train" / "a_jpg.rf.aaa.txt").read_text().splitlines()
    classes = sorted(int(line.split()[0]) for line in lines)
    assert classes == [0, 1]
    first = lines[0].split()
    assert first[0] == "1", "原类别 0（Dead）应映射到 dead_fish=1"
    assert len(first) == 5, "检测标签必须是 5 列"


def test_data_yaml_has_names_in_order(tmp_path):
    source = make_source(tmp_path / "raw")
    out = tmp_path / "out"
    convert_ras_mortdb(source, out, link="copy")
    payload = yaml.safe_load((out / "data.yaml").read_text(encoding="utf-8"))
    assert payload["names"] == {0: "live_fish", 1: "dead_fish"}
    assert payload["train"] == "images/train"
    assert payload["val"] == "images/val"
    assert payload["test"] == "images/test"


def test_missing_label_counts_and_writes_empty(tmp_path):
    source = make_source(tmp_path / "raw")
    (source / "dataset" / "valid" / "labels" / "d.txt").unlink()
    out = tmp_path / "out"
    report = convert_ras_mortdb(source, out, link="copy")
    assert report.missing_labels["val"] == 1
    assert (out / "labels" / "val" / "d.txt").read_text() == ""


def test_unknown_class_index_raises(tmp_path):
    source = make_source(tmp_path / "raw")
    (source / "dataset" / "valid" / "labels" / "d.txt").write_text(
        "5 0.5 0.5 0.2 0.2\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="未知类别索引 5"):
        convert_ras_mortdb(source, tmp_path / "out", link="copy")


def test_unnormalised_coordinates_raise(tmp_path):
    source = make_source(tmp_path / "raw")
    (source / "dataset" / "valid" / "labels" / "d.txt").write_text(
        "0 320 240 64 64\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="未归一化"):
        convert_ras_mortdb(source, tmp_path / "out", link="copy")


def test_leak_between_splits_raises(tmp_path):
    source = make_source(tmp_path / "raw")
    (source / "dataset" / "test" / "images" / "a_jpg.rf.zzz.jpg").write_bytes(b"x")
    (source / "dataset" / "test" / "labels" / "a_jpg.rf.zzz.txt").write_text(
        "0 0.5 0.5 0.2 0.2\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="泄漏"):
        convert_ras_mortdb(source, tmp_path / "out", link="copy")


def test_missing_dataset_dir_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="dataset"):
        convert_ras_mortdb(tmp_path / "nope", tmp_path / "out")
