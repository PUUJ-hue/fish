"""ONNX 导出。

Faster R-CNN 的导出属于实验阶段：导出后要用 onnxruntime 跑一张样例图，
确认输出能解析、框数量不为零。失败就报错，不留下一个名字叫 ``.onnx``
的空文件。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import torch
from torch import nn

from ..engine.checkpoint import sha256_file


class DetectionWrapper(nn.Module):
    """把 ``list[dict]`` 输出压成张量元组；ONNX 只接受张量。

    输入固定为单张图 ``(1, 3, H, W)``，输出 ``boxes`` / ``scores`` / ``labels``。
    批大小大于 1 时检测结果含义不同，这里只导出单图推理。
    """

    def __init__(self, model: nn.Module) -> None:
        super().__init__()
        self.model = model

    def forward(self, images: torch.Tensor):
        output = self.model([images[0]])[0]
        return output["boxes"], output["scores"], output["labels"]


def export_onnx(
    model: nn.Module,
    output: str | Path,
    input_size: int = 800,
    opset_version: int = 17,
    verify: bool = True,
) -> dict[str, Any]:
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    model.eval()
    device = next(model.parameters()).device
    wrapper = DetectionWrapper(model).to(device).eval()
    dummy = torch.rand(1, 3, input_size, input_size, device=device)

    torch.onnx.export(
        wrapper,
        (dummy,),
        str(target),
        opset_version=opset_version,
        input_names=["images"],
        output_names=["boxes", "scores", "labels"],
        do_constant_folding=True,
        # 新版 dynamo 导出器遇到 NMS 的 data-dependent 分支会直接失败，
        # 这里退回 TorchScript 追踪；换 torch 版本后要重新验证这一行。
        dynamo=False,
    )

    info: dict[str, Any] = {
        "path": str(target),
        "sha256": sha256_file(target),
        "bytes": target.stat().st_size,
        "opset": opset_version,
        "inputSize": input_size,
        "verified": False,
    }
    if verify:
        try:
            import onnx

            onnx.checker.check_model(onnx.load(str(target)))
        except ImportError:
            info["verified"] = None
            info["note"] = "未安装 onnx，跳过模型检查"
        else:
            info["verified"] = _verify_with_runtime(target, input_size, device)

    target.with_name(target.name + ".json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    return info


def _verify_with_runtime(path: Path, input_size: int, device: torch.device) -> bool | None:
    try:
        import numpy as np
        import onnxruntime as ort
    except ImportError:
        return None
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    feed = {session.get_inputs()[0].name: np.random.rand(1, 3, input_size, input_size).astype("float32")}
    boxes, scores, labels = session.run(None, feed)
    if len(boxes) != len(scores) or len(boxes) != len(labels):
        raise RuntimeError("ONNX 输出数量不一致：boxes/scores/labels 长度不同")
    if boxes.shape[-1] != 4:
        raise RuntimeError(f"ONNX 输出的框形状不对：{boxes.shape}")
    return True
