"""活鱼实例分割模块（``seg``）的接口实现。

本文件是该模块**唯一对外入口**：其它模块不 import 这里，只有
``training/control/run.py`` 会按模块代号加载并调用下列函数。

目录（**完全自包含**，框架独立维护，不从别的模块引用）：

    training/modules/segmentation/
    ├─ api.py        本文件：模块接口
    ├─ fish_train/   本模块自带的 YOLO26 训练框架（config/labels/engine/datasets/...）
    ├─ configs/      基线 exp-002-usis10k-seg.yaml + seg-NNN-*.yaml
    ├─ src/          分割专属实现（掩码质量检查、后处理）
    └─ README.md

框架导入是**惰性**的（在 train/evaluate/export 里才 import），这样控制程序
``--list`` 只调用 ``describe()`` 时不会加载训练代码，也避免同一进程内与二分类模块的
同名 ``fish_train`` 包互相覆盖。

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


def _framework() -> tuple[Any, Any, Any, Any]:
    """惰性导入本模块自带的 ``fish_train`` 包。"""
    if str(MODULE_ROOT) not in sys.path:
        sys.path.insert(0, str(MODULE_ROOT))
    from fish_train.config import Config, load_config  # noqa: PLC0415
    from fish_train.engine import evaluate, export_onnx, train  # noqa: PLC0415

    return Config, load_config, train, (evaluate, export_onnx)


def describe() -> dict[str, Any]:
    return {
        "module": MODULE,
        "title": TITLE,
        "owner": OWNER,
        "task": TASK,
        "default_config": str(default_config_path()),
        "configs_dir": str(MODULE_ROOT / "configs"),
        "framework": str(MODULE_ROOT / "fish_train"),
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
) -> Any:
    _, load, _, _ = _framework()
    path = Path(config_path) if config_path else default_config_path()
    return load(path, parse_overrides(overrides))


def train(config: Any) -> dict[str, Any]:
    """训练分割模型，返回 run 目录、权重哈希和指标摘要（含 box/mask）。"""
    _, _, train_fn, _ = _framework()
    return train_fn(config)


def evaluate(config: Any, weights: str | Path, split: str | None = None) -> dict[str, Any]:
    """评估分割模型；掩码质量、box/mask 指标复用本模块框架的评估结果。"""
    _, _, _, (evaluate_fn, _) = _framework()
    return evaluate_fn(config, weights, split)


def export(weights: str | Path, output: str | Path | None = None, **kwargs: Any) -> dict[str, Any]:
    _, _, _, (_, export_fn) = _framework()
    return export_fn(weights, output, **kwargs)
