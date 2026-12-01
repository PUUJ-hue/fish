"""活鱼死鱼二分类模块（``cls``）的接口实现。

本文件是该模块**唯一对外入口**：其它模块不 import 这里，只有
``training/control/run.py`` 会按模块代号加载并调用下列函数。

主责（初始建议）：姜瀚镇。代码基线由刘浩洋提交。

目录：
    training/modules/classification/   本模块（configs/、src/）
    training/framework/                共享内核（只读）
    training/configs/                  共享基线配置（exp-001 二分类）
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Sequence

MODULE = "cls"
TITLE = "活鱼死鱼二分类"
OWNER = "姜瀚镇"
TASK = "detect"
#: 相对 ``training/`` 的默认配置（基线保留在共享 configs，新实验放本模块 configs/）
DEFAULT_CONFIG = "configs/exp-001-ras-mortdb.yaml"

TRAINING_ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = TRAINING_ROOT / "framework"
if str(FRAMEWORK) not in sys.path:
    sys.path.insert(0, str(FRAMEWORK))

from fish_train.config import Config, load_config as _load_config  # noqa: E402
from fish_train.engine import evaluate as _evaluate  # noqa: E402
from fish_train.engine import export_onnx as _export  # noqa: E402
from fish_train.engine import train as _train  # noqa: E402


def describe() -> dict[str, Any]:
    """模块元信息，供控制程序列举和校验。"""
    return {
        "module": MODULE,
        "title": TITLE,
        "owner": OWNER,
        "task": TASK,
        "default_config": str(default_config_path()),
        "configs_dir": str(TRAINING_ROOT / "modules" / "classification" / "configs"),
    }


def default_config_path() -> Path:
    return TRAINING_ROOT / DEFAULT_CONFIG


def parse_overrides(overrides: Sequence[str] | None) -> dict[str, str]:
    """把 ``["train.epochs=20", "model.imgsz=640"]`` 解析成映射。"""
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
    """训练二分类模型，返回 run 目录、权重哈希和指标摘要。"""
    return _train(config)


def evaluate(
    config: Config,
    weights: str | Path,
    split: str | None = None,
) -> dict[str, Any]:
    """评估二分类模型；类别级指标与死鱼误报漏报复用共享评估结果。"""
    return _evaluate(config, weights, split)


def export(weights: str | Path, output: str | Path | None = None, **kwargs: Any) -> dict[str, Any]:
    return _export(weights, output, **kwargs)
