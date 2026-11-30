"""源图键与跨集合泄漏检查。"""

from __future__ import annotations

import pytest

from fish_train.datasets.source_key import assert_no_leaks, find_leaks, source_key


def test_source_key_strips_roboflow_suffix():
    name = "tl_0031_0153_20221022_001226_jpg.rf.5a6ee26f647296aab6267d96b17ced6f.jpg"
    assert source_key(name) == "tl_0031_0153_20221022_001226_jpg"


def test_source_key_keeps_plain_names():
    assert source_key("frame-0001.jpg") == "frame-0001"


def test_find_leaks_detects_duplicate_source():
    splits = {
        "train": ["a_jpg.rf.111.jpg", "b_jpg.rf.222.jpg"],
        "val": ["a_jpg.rf.333.jpg"],
    }
    leaks = find_leaks(splits)
    assert list(leaks) == ["a_jpg"]


def test_no_leak_returns_empty():
    splits = {"train": ["a.jpg"], "val": ["b.jpg"]}
    assert find_leaks(splits) == {}


def test_assert_no_leaks_raises_with_count():
    splits = {"train": ["a.jpg", "b.jpg"], "test": ["a.jpg"]}
    with pytest.raises(ValueError, match="1 张源图"):
        assert_no_leaks(splits)
