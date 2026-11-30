"""检测指标。"""

from __future__ import annotations

from .detection import average_precision, evaluate, format_summary, iou_xyxy

__all__ = ["average_precision", "evaluate", "format_summary", "iou_xyxy"]
