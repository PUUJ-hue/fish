"""配置加载、校验与到 Ultralytics 参数的翻译。"""

from __future__ import annotations

from pathlib import Path

import pytest

from fish_train.config import ConfigError, dump_config, load_config, train_kwargs

MINIMAL = """
run:
  name: unit-test
task: detect
model:
  weights: yolo26n.yaml
  imgsz: 416
data:
  root: data/ds
  classes: [live_fish, dead_fish]
"""

SEGMENT = """
run:
  name: unit-seg
task: segment
model:
  weights: yolo26n-seg.yaml
  imgsz: 640
data:
  root: data/seg
  classes: [live_fish]
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_minimal_config_uses_defaults(tmp_path):
    config = load_config(write(tmp_path, MINIMAL))
    assert config.train.epochs == 10
    assert config.train.optimizer == "SGD"
    assert config.eval.split == "val"
    assert config.data.yaml == "data.yaml"


def test_unknown_field_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="未知字段"):
        load_config(write(tmp_path, MINIMAL + "  extra: 1\n"))


def test_missing_required_field_is_rejected(tmp_path):
    text = MINIMAL.replace("task: detect\n", "")
    with pytest.raises(ConfigError, match="缺少必填字段 task"):
        load_config(write(tmp_path, text))


def test_segment_requires_seg_weights(tmp_path):
    text = SEGMENT.replace("yolo26n-seg.yaml", "yolo26n.yaml")
    with pytest.raises(ConfigError, match="task=segment"):
        load_config(write(tmp_path, text))


def test_detect_with_seg_weights_is_rejected(tmp_path):
    text = MINIMAL.replace("yolo26n.yaml", "yolo26n-seg.pt")
    with pytest.raises(ConfigError, match="分割权重"):
        load_config(write(tmp_path, text))


def test_imgsz_must_be_multiple_of_32(tmp_path):
    text = MINIMAL.replace("imgsz: 416", "imgsz: 400")
    with pytest.raises(ConfigError, match="imgsz"):
        load_config(write(tmp_path, text))


def test_bad_optimizer_is_rejected(tmp_path):
    text = MINIMAL + "train:\n  optimizer: rmsprop\n"
    with pytest.raises(ConfigError, match="train.optimizer"):
        load_config(write(tmp_path, text))


def test_close_mosaic_cannot_exceed_epochs(tmp_path):
    text = MINIMAL + "train:\n  epochs: 5\n  close_mosaic: 10\n"
    with pytest.raises(ConfigError, match="close_mosaic"):
        load_config(write(tmp_path, text))


def test_yaml_path_resolves_against_root(tmp_path):
    config = load_config(write(tmp_path, MINIMAL))
    assert config.data.yaml_path == Path("data/ds/data.yaml")


def test_dump_roundtrip(tmp_path):
    config = load_config(write(tmp_path, MINIMAL))
    again = load_config(write(tmp_path, dump_config(config)))
    assert dump_config(again) == dump_config(config)


def test_train_kwargs_carry_core_fields(tmp_path):
    config = load_config(write(tmp_path, SEGMENT))
    kwargs = train_kwargs(config)
    assert kwargs["imgsz"] == 640
    assert kwargs["epochs"] == 10
    assert kwargs["seed"] == 0
    assert kwargs["deterministic"] is True
    assert kwargs["exist_ok"] is False
    assert kwargs["hsv_h"] == pytest.approx(0.015)
    assert str(kwargs["data"]).endswith("data.yaml")
