"""活鱼实例分割模块（``seg``）的接口实现。

本文件是该模块**唯一对外入口**：其它模块不 import 这里，只有
``training/control/run.py`` 会按模块代号加载并调用下列函数。

目录：

    training/modules/segmentation/
    ├─ api.py        本文件：模块接口
    ├─ configs/      基线 exp-002-usis10k-seg.yaml + seg-NNN-*.yaml
    ├─ src/          分割专属实现（掩码质量检查、后处理）
    └─ README.md

框架复用：分割与二分类共用同一套 YOLO26 训练框架，物理位置在
``training/modules/classification/fish_train``。这是唯一允许的方向性复用
（seg → cls），不得反向依赖；要改框架必须走跨模块 PR。

主责（初始建议）：刘浩洋。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Sequence

MODULE = "seg"
TITLE = "活鱼实例分割"
OWNER = "刘浩洋"
TASK = "segment"
#: 相对 ``training/`` 的默认配置
DEFAULT_CONFIG = "modules/segmentation/configs/exp-002-usis10k-seg.yaml"

TRAINING_ROOT = Path(__file__).resolve().parents[2]
MODULE_ROOT = Path(__file__).resolve().parent
#: 框架包由二分类模块提供（同作者提交的通用 YOLO26 实现）
FRAMEWORK_ROOT = MODULE_ROOT.parent / "classification"
for entry in (str(MODULE_ROOT), str(FRAMEWORK_ROOT)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from fish_train.config import Config, load_config as _load_config  # noqa: E402
from fish_train.engine import evaluate as _evaluate  # noqa: E402
from fish_train.engine import export_onnx as _export  # noqa: E402
from fish_train.engine import train as _train  # noqa: E402


def describe() -> dict[str, Any]:
    return {
        "module": MODULE,
        "title": TITLE,
        "owner": OWNER,
        "task": TASK,
        "default_config": str(default_config_path()),
        "configs_dir": str(MODULE_ROOT / "configs"),
        "framework": str(FRAMEWORK_ROOT / "fish_train"),
    }


def default_config_path() -> Path:
    return TRAINING_ROOT / DEFAULT_CONFIG


def parse_overrides(overrides: Sequence[str] | None) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in overrides or []:
        key, separator, value = item.partition("=")
        if not separator:
            raise ValueError(f"覆盖参数必须写成 key=value，收到 {item!r}")
        parsed[key.strip()] = value.strip()
    return parsed


def load_config(
    config_path: str | Path | None = None,
    overrides: Sequence[str] | None = None,
) -> Config:
    path = Path(config_path) if config_path else default_config_path()
    return _load_config(path, parse_overrides(overrides))


def train(config: Config) -> dict[str, Any]:
    """训练分割模型，返回 run 目录、权重哈希和指标摘要（含 box/mask）。"""
    return _train(config)


def evaluate(
    config: Config,
    weights: str | Path,
    split: str | None = None,
) -> dict[str, Any]:
    """评估分割模型；掩码质量、box/mask 指标复用共享评估结果。"""
    return _evaluate(config, weights, split)


def export(weights: str | Path, output: str | Path | None = None, **kwargs: Any) -> dict[str, Any]:
    return _export(weights, output, **kwargs)
