"""让测试可以直接 import fish_train，不需要先安装包。

框架包 ``fish_train`` 物理位置在二分类模块内：
``training/modules/classification/fish_train``。
"""

from __future__ import annotations

import sys
from pathlib import Path

FRAMEWORK_ROOT = Path(__file__).resolve().parents[1] / "modules" / "classification"
if str(FRAMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(FRAMEWORK_ROOT))
