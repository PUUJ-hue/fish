"""训练期图像增强。

水下颜色偏移、浑浊、反光属于训练策略实验（技术设计 7.2 节第 6 步），
默认强度 0，即不改变 baseline。所有增强只改图像和框坐标，不改标签语义。
"""

from __future__ import annotations

import random

import torch

from ..config import AugmentConfig

LUMA_WEIGHTS = torch.tensor([0.299, 0.587, 0.114], dtype=torch.float32).view(3, 1, 1)
HAZE_COLOR = (0.55, 0.62, 0.55)


def apply_augment(
    image: torch.Tensor,
    boxes: list[list[float]],
    config: AugmentConfig,
) -> tuple[torch.Tensor, list[list[float]]]:
    """image 形状 (3, H, W)、取值 0~1；boxes 为像素坐标 [x1, y1, x2, y2]。"""
    boxes = [list(box) for box in boxes]

    if config.hflip > 0 and random.random() < config.hflip:
        width = image.shape[-1]
        image = torch.flip(image, dims=[-1])
        boxes = [[width - x2, y1, width - x1, y2] for x1, y1, x2, y2 in boxes]

    if config.brightness > 0:
        gain = 1.0 + random.uniform(-config.brightness, config.brightness)
        image = image * gain

    if config.contrast > 0:
        gain = 1.0 + random.uniform(-config.contrast, config.contrast)
        mean = image.mean()
        image = (image - mean) * gain + mean

    if config.saturation > 0:
        gain = 1.0 + random.uniform(-config.saturation, config.saturation)
        gray = (image * LUMA_WEIGHTS).sum(dim=0, keepdim=True)
        image = gray + (image - gray) * gain

    if config.color_cast > 0:
        gains = [
            1.0 + random.uniform(-config.color_cast, config.color_cast) for _ in range(3)
        ]
        image = image * torch.tensor(gains, dtype=image.dtype).view(3, 1, 1)

    if config.haze > 0:
        alpha = random.uniform(0.0, config.haze)
        haze = torch.tensor(HAZE_COLOR, dtype=image.dtype).view(3, 1, 1)
        image = image * (1.0 - alpha) + haze * alpha

    return image.clamp_(0.0, 1.0), boxes
