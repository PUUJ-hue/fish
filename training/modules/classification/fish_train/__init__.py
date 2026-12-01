"""fish 训练工程（YOLO26）。

这里只导出不依赖 ultralytics / torch 的部分，保证没有 GPU 的机器也能加载配置、
转换数据集和跑单元测试。
"""

from __future__ import annotations

from .config import Config, ConfigError, dump_config, load_config, train_kwargs
from .labels import CLASSES, DEAD_INDEX, LIVE_INDEX, class_index

__version__ = "0.2.0"

__all__ = [
    "CLASSES",
    "Config",
    "ConfigError",
    "DEAD_INDEX",
    "LIVE_INDEX",
    "class_index",
    "dump_config",
    "load_config",
    "train_kwargs",
    "__version__",
]
