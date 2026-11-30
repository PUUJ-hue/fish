"""配置加载与校验。"""

from __future__ import annotations

from pathlib import Path

import pytest

from fish_train.config import ConfigError, dump_config, load_config

MINIMAL = """
run:
  name: unit-test
data:
  version: dataset-test
  train_manifest: train.jsonl
  val_manifest: val.jsonl
  classes: [fish]
train:
  epochs: 2
  batch_size: 1
  learning_rate: 0.001
"""


def write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_minimal_config_uses_defaults(tmp_path):
    config = load_config(write_config(tmp_path, MINIMAL))
    assert config.run.name == "unit-test"
    assert config.run.seed == 0
    assert config.model.name == "fasterrcnn_mobilenet_v3_large_fpn"
    assert config.data.group_key == "videoId"
    assert config.train.learning_rate == pytest.approx(0.001)


def test_unknown_field_is_rejected(tmp_path):
    text = MINIMAL + "  extra: 1\n"
    with pytest.raises(ConfigError, match="未知字段"):
        load_config(write_config(tmp_path, text))


def test_missing_required_field_is_rejected(tmp_path):
    text = """
run: {}
data:
  version: v
  train_manifest: train.jsonl
  val_manifest: val.jsonl
"""
    with pytest.raises(ConfigError, match="缺少必填字段 name"):
        load_config(write_config(tmp_path, text))


def test_wrong_type_is_rejected(tmp_path):
    text = MINIMAL.replace("epochs: 2", 'epochs: "2"')
    with pytest.raises(ConfigError, match="需要整数"):
        load_config(write_config(tmp_path, text))


def test_invalid_optimizer_fails_validation(tmp_path):
    text = MINIMAL + "  optimizer: rmsprop\n"
    with pytest.raises(ConfigError, match="train.optimizer"):
        load_config(write_config(tmp_path, text))


def test_warmup_longer_than_epochs_fails_validation(tmp_path):
    text = MINIMAL + "  warmup_epochs: 5\n"
    with pytest.raises(ConfigError, match="warmup_epochs"):
        load_config(write_config(tmp_path, text))


def test_manifest_path_uses_data_root(tmp_path):
    text = MINIMAL.replace(
        "  version: dataset-test", "  version: dataset-test\n  root: /data/fish"
    )
    config = load_config(write_config(tmp_path, text))
    assert config.manifest_file("train") == Path("/data/fish/train.jsonl")


def test_missing_split_raises(tmp_path):
    config = load_config(write_config(tmp_path, MINIMAL))
    with pytest.raises(ConfigError, match="test_manifest"):
        config.manifest_file("test")


def test_dump_config_roundtrips(tmp_path):
    config = load_config(write_config(tmp_path, MINIMAL))
    again = load_config(write_config(tmp_path, dump_config(config)))
    assert dump_config(again) == dump_config(config)
