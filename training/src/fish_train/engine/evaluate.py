"""评估：把模型输出转成 ``metrics.detection`` 需要的纯 Python 结构。

模型输出是 GPU 张量，指标模块只认列表和字典，两层分开以后指标可以在
没有 GPU 的机器上回归。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

import torch
from torch import nn
from torch.utils.data import DataLoader

from ..config import Config
from ..data.dataset import FrameDataset, collate
from ..data.manifest import read_manifest, validate_frames
from ..labels import HEALTH_STATES
from ..metrics.detection import evaluate


def _prediction_records(
    output: dict[str, torch.Tensor], classes: Sequence[str], score_threshold: float
) -> list[dict[str, Any]]:
    boxes = output["boxes"].detach().cpu().tolist()
    labels = output["labels"].detach().cpu().tolist()
    scores = output["scores"].detach().cpu().tolist()
    health = output.get("health")
    records = []
    for index, (xyxy, label, score) in enumerate(zip(boxes, labels, scores)):
        if score < score_threshold or not 1 <= int(label) <= len(classes):
            continue
        record: dict[str, Any] = {
            "xyxy": [float(value) for value in xyxy],
            "class": classes[int(label) - 1],
            "score": float(score),
        }
        if health is not None:
            record["health"] = HEALTH_STATES[int(health[index].item())]
        records.append(record)
    return records


def _ground_truth_records(
    target: dict[str, Any], classes: Sequence[str]
) -> dict[str, Any]:
    boxes = target["boxes"].detach().cpu().tolist()
    labels = target["labels"].detach().cpu().tolist()
    health = target["health"].detach().cpu().tolist()
    return {
        "imageId": target["imageId"],
        "scene": list(target.get("scene") or []),
        "boxes": [
            {
                "xyxy": [float(value) for value in box],
                "class": classes[int(label) - 1],
                "health": HEALTH_STATES[int(state)],
            }
            for box, label, state in zip(boxes, labels, health)
        ],
    }


@torch.no_grad()
def collect(
    model: nn.Module,
    loader: DataLoader,
    classes: Sequence[str],
    device: torch.device,
    score_threshold: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    model.eval()
    predictions: list[dict[str, Any]] = []
    ground_truths: list[dict[str, Any]] = []
    for images, targets in loader:
        outputs = model([image.to(device) for image in images])
        for output, target in zip(outputs, targets):
            predictions.append(
                {
                    "imageId": target["imageId"],
                    "boxes": _prediction_records(output, classes, score_threshold),
                }
            )
            ground_truths.append(_ground_truth_records(target, classes))
    return predictions, ground_truths


def evaluate_loader(
    model: nn.Module,
    loader: DataLoader,
    classes: Sequence[str],
    device: torch.device,
    score_threshold: float,
    conf_threshold: float = 0.5,
    iou_thresholds: Sequence[float] = (0.5, 0.75),
) -> dict[str, Any]:
    predictions, ground_truths = collect(model, loader, classes, device, score_threshold)
    return evaluate(
        predictions,
        ground_truths,
        classes,
        iou_thresholds=iou_thresholds,
        conf_threshold=conf_threshold,
    )


def evaluate_checkpoint(
    config: Config,
    checkpoint: str | Path,
    split: str = "val",
    output: str | Path | None = None,
) -> dict[str, Any]:
    from ..models.builder import build_model
    from .checkpoint import load_checkpoint

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    frames = read_manifest(config.manifest_file(split))
    errors = validate_frames(frames, config.data.classes)
    if errors:
        raise ValueError(f"{split} manifest 校验失败：\n- " + "\n- ".join(errors[:20]))
    dataset = FrameDataset(frames, config.image_root, config.data.classes)
    loader = DataLoader(
        dataset,
        batch_size=1,
        shuffle=False,
        num_workers=config.train.num_workers,
        collate_fn=collate,
        pin_memory=device.type == "cuda",
    )
    model = build_model(config.model, len(config.data.classes))
    payload = load_checkpoint(checkpoint, model)
    model.to(device)
    result = evaluate_loader(
        model, loader, config.data.classes, device, config.model.score_threshold
    )
    result["checkpoint"] = str(checkpoint)
    result["checkpointEpoch"] = payload.get("epoch")
    if output is not None:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
