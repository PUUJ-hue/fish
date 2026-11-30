"""Dataset：读 manifest 返回图像张量和检测目标。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import numpy as np
import torch
from PIL import Image
from torch.utils.data import Dataset

from ..config import AugmentConfig
from ..labels import class_index, health_index
from .augment import apply_augment


class FrameDataset(Dataset):
    """一帧一条样本。boxes 为空表示负样本帧，训练时只贡献背景损失。"""

    def __init__(
        self,
        frames: Sequence[dict[str, Any]],
        root: str | Path,
        classes: Sequence[str],
        augment: AugmentConfig | None = None,
    ) -> None:
        self.frames = list(frames)
        self.root = Path(root)
        self.classes = list(classes)
        self.augment = augment or AugmentConfig()

    def __len__(self) -> int:
        return len(self.frames)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, dict[str, Any]]:
        frame = self.frames[index]
        image = load_image(self.root / frame["imagePath"])
        boxes = [list(box["xyxy"]) for box in frame["boxes"]]
        labels = [class_index(self.classes, box["class"]) for box in frame["boxes"]]
        health = [health_index(box.get("health", "UNCERTAIN")) for box in frame["boxes"]]
        if boxes:
            image, boxes = apply_augment(image, boxes, self.augment)
        target = {
            "boxes": torch.as_tensor(boxes, dtype=torch.float32).reshape(-1, 4),
            "labels": torch.as_tensor(labels, dtype=torch.int64),
            "health": torch.as_tensor(health, dtype=torch.int64),
            "imageId": frame["frameId"],
            "videoId": str(frame["videoId"]),
            "scene": list(frame.get("scene") or []),
        }
        return image, target


def load_image(path: Path) -> torch.Tensor:
    if not path.is_file():
        raise FileNotFoundError(f"图像不存在：{path}；检查 data.root 和 imagePath")
    with Image.open(path) as handle:
        array = np.array(handle.convert("RGB"), dtype=np.uint8, copy=True)
    return torch.from_numpy(array).permute(2, 0, 1).to(torch.float32) / 255.0


def collate(batch: Sequence[tuple[torch.Tensor, dict[str, Any]]]):
    """检测模型要求每张图一个尺寸，不能堆成方形 batch。"""
    images, targets = zip(*batch)
    return list(images), list(targets)
