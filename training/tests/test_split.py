"""整组划分与泄漏检查。"""

from __future__ import annotations

import pytest

from fish_train.data.split import (
    check_splits,
    find_leaks,
    split_frames,
    split_groups,
)


def test_split_is_deterministic_and_covers_all_groups():
    groups = [f"v{index:02d}" for index in range(10)]
    first = split_groups(groups, seed=0)
    second = split_groups(groups, seed=0)
    assert first == second
    assert sorted(sum(first.values(), [])) == sorted(groups)
    assert first["train"] and first["val"] and first["test"]


def test_different_seed_changes_assignment():
    groups = [f"v{index:02d}" for index in range(10)]
    assert split_groups(groups, seed=0) != split_groups(groups, seed=1)


def test_single_group_goes_to_train():
    result = split_groups(["only"], seed=0)
    assert result == {"train": ["only"], "val": [], "test": []}


def test_two_groups_do_not_crash():
    result = split_groups(["a", "b"], seed=0)
    assert sorted(sum(result.values(), [])) == ["a", "b"]


def test_leak_detection_reports_group():
    frames = [
        {"frameId": "a", "videoId": "v1"},
        {"frameId": "b", "videoId": "v1"},
    ]
    leaks = find_leaks({"train": frames[:1], "val": frames[1:]})
    assert len(leaks) == 1
    assert "v1" in leaks[0]


def test_check_splits_raises_on_leak():
    frames = [{"frameId": "a", "videoId": "v1"}, {"frameId": "b", "videoId": "v1"}]
    with pytest.raises(ValueError, match="泄漏"):
        check_splits({"train": frames[:1], "test": frames[1:]})


def test_split_frames_keeps_every_frame_once():
    frames = [
        {"frameId": f"v{index}-{frame}", "videoId": f"v{index}"}
        for index in range(6)
        for frame in range(3)
    ]
    parts = split_frames(frames, seed=0)
    assert sum(len(value) for value in parts.values()) == len(frames)
    check_splits(parts)


def test_group_key_can_be_pond():
    frames = [
        {"frameId": "a", "videoId": "v1", "pondId": "A-01"},
        {"frameId": "b", "videoId": "v2", "pondId": "A-01"},
    ]
    leaks = find_leaks({"train": frames[:1], "val": frames[1:]}, group_key="pondId")
    assert leaks and "A-01" in leaks[0]
