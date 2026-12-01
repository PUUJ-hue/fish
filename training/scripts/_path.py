"""把共享内核 ``framework`` 加进 sys.path，脚本可以直接用 ``python training/scripts/xxx.py`` 运行。

共享内核不含业务逻辑（配置、类别契约、训练/评估/导出循环、数据转换），
三个功能模块和脚本都以只读方式使用它。
"""

from __future__ import annotations

import sys
from pathlib import Path

FRAMEWORK = Path(__file__).resolve().parents[1] / "framework"
if str(FRAMEWORK) not in sys.path:
    sys.path.insert(0, str(FRAMEWORK))
