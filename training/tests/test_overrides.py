"""命令行覆盖：类型解释、任务联动、错误路径。"""

from __future__ import annotations

from pathlib import Path

import pytest

from fish_train.config import ConfigError, load_config

BASE = """
run:
  name: override-test
task: detect
model:
  weights: yolo26n.yaml
  imgsz: 416
data:
  root: data/ds
  classes: [live_fish, dead_fish]
train:
  epochs: 10
  amp: true
eval:
  conf: 0.001
"""


def write(tmp_path: Path, text: str = BASE) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_override_int_and_float(tmp_path):
    config = load_config(
        write(tmp_path), {"train.epochs": "3", "train.lr0": "0.02", "model.imgsz": "320"}
    )
    assert config.train.epochs == 3
    assert config.train.lr0 == pytest.approx(0.02)
    assert config.model.imgsz == 320


def test_override_bool(tmp_path):
    config = load_config(write(tmp_path), {"train.amp": "false", "train.cos_lr": "0"})
    assert config.train.amp is False
    assert config.train.cos_lr is False


def test_override_list(tmp_path):
    config = load_config(write(tmp_path), {"data.classes": "live_fish"})
    assert config.data.classes == ["live_fish"]


def test_override_string(tmp_path):
    config = load_config(write(tmp_path), {"run.name": "exp-003-ablation"})
    assert config.run.name == "exp-003-ablation"


def test_unknown_path_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="未知配置路径"):
        load_config(write(tmp_path), {"train.lr": "0.1"})


def test_bad_int_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="需要整数"):
        load_config(write(tmp_path), {"train.epochs": "ten"})


def test_task_switch_supplies_seg_weights(tmp_path):
    config = load_config(write(tmp_path), {"task": "segment"})
    assert config.task == "segment"
    assert config.model.weights == "yolo26n-seg.yaml"


def test_task_switch_keeps_explicit_model(tmp_path):
    config = load_config(
        write(tmp_path), {"task": "segment", "model.weights": "yolo26s-seg.pt"}
    )
    assert config.model.weights == "yolo26s-seg.pt"


def test_overrides_are_revalidated(tmp_path):
    with pytest.raises(ConfigError, match="imgsz"):
        load_config(write(tmp_path), {"model.imgsz": "400"})
