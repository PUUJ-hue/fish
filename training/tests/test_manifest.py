"""manifest 校验与统计。"""

from __future__ import annotations

from pathlib import Path

from fish_train.data.manifest import (
    dataset_stats,
    read_manifest,
    validate_frames,
    write_manifest,
)


def make_frame(**overrides):
    frame = {
        "frameId": "v1#000001",
        "videoId": "v1",
        "imagePath": "v1/000001.jpg",
        "width": 1920,
        "height": 1080,
        "boxes": [{"xyxy": [10, 10, 100, 100], "class": "fish", "health": "LIVE"}],
    }
    frame.update(overrides)
    return frame


def test_valid_frame_passes():
    assert validate_frames([make_frame()], ["fish"]) == []


def test_empty_boxes_are_allowed():
    assert validate_frames([make_frame(boxes=[])], ["fish"]) == []


def test_out_of_bounds_box_is_reported():
    errors = validate_frames(
        [make_frame(boxes=[{"xyxy": [10, 10, 2000, 100], "class": "fish"}])], ["fish"]
    )
    assert any("越界" in error for error in errors)


def test_unknown_class_is_reported():
    errors = validate_frames(
        [make_frame(boxes=[{"xyxy": [10, 10, 100, 100], "class": "shark"}])], ["fish"]
    )
    assert any("未知类别" in error for error in errors)


def test_unknown_health_is_reported():
    errors = validate_frames(
        [make_frame(boxes=[{"xyxy": [10, 10, 100, 100], "class": "fish", "health": "DEAD"}])],
        ["fish"],
    )
    assert any("未知健康状态" in error for error in errors)


def test_duplicate_frame_id_is_reported():
    errors = validate_frames([make_frame(), make_frame()], ["fish"])
    assert any("重复" in error for error in errors)


def test_missing_field_is_reported():
    frame = make_frame()
    del frame["width"]
    errors = validate_frames([frame], ["fish"])
    assert any("缺字段" in error for error in errors)


def test_roundtrip_and_stats(tmp_path: Path):
    frames = [
        make_frame(),
        make_frame(frameId="v2#000001", videoId="v2", boxes=[]),
        make_frame(
            frameId="v2#000002",
            videoId="v2",
            scene=["low_light"],
            boxes=[
                {
                    "xyxy": [20, 20, 60, 60],
                    "class": "fish",
                    "health": "SUSPECTED_DEAD",
                }
            ],
        ),
    ]
    path = write_manifest(frames, tmp_path / "train.jsonl")
    loaded = read_manifest(path)
    assert len(loaded) == 3

    stats = dataset_stats(loaded)
    assert stats["frames"] == 3
    assert stats["framesWithBoxes"] == 2
    assert stats["boxes"] == 2
    assert stats["groups"] == 2
    assert stats["byClass"] == {"fish": 2}
    assert stats["byHealth"] == {"LIVE": 1, "SUSPECTED_DEAD": 1}
    assert stats["byScene"] == {"low_light": 1}
