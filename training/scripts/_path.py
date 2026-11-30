"""把 ``src`` 加进 sys.path，脚本可以直接用 ``python training/scripts/xxx.py`` 运行。"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
