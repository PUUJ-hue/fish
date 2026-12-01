"""把共享内核 ``framework`` 加进 sys.path，数据工具可以直接用 ``python training/tools/xxx.py`` 运行。

本目录只放**数据准备工具**（下载、转换、smoke 数据集）；训练/评估/导出入口统一在
``training/control/run.py``，不要在这里再写一套入口。
"""

from __future__ import annotations

import sys
from pathlib import Path

FRAMEWORK = Path(__file__).resolve().parents[1] / "framework"
if str(FRAMEWORK) not in sys.path:
    sys.path.insert(0, str(FRAMEWORK))
