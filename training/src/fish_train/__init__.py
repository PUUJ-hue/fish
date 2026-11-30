"""fish 训练工程。

这里只导出不依赖 torch 的部分，保证在没有 GPU 的机器上也能加载配置、
校验 manifest 和跑指标单元测试。
"""

from __future__ import annotations

from .config import Config, ConfigError, dump_config, load_config
from .labels import HEALTH_STATES, class_index, health_index

__version__ = "0.1.0"

__all__ = [
    "Config",
    "ConfigError",
    "HEALTH_STATES",
    "class_index",
    "dump_config",
    "health_index",
    "load_config",
    "__version__",
]
