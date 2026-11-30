"""检测模型构建。

现在只提供 Faster R-CNN 两种骨干，``configs/`` 里切换即可做结构对比。
新增结构时在这里加分支，同时更新 ``config.MODEL_NAMES``，不要让配置里出现
框架不认识的名字。
"""

from __future__ import annotations

import torchvision
from torch import nn
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from ..config import ModelConfig

WEIGHTS_ENUM = {
    "fasterrcnn_mobilenet_v3_large_fpn": "FasterRCNN_MobileNet_V3_Large_FPN_Weights",
    "fasterrcnn_resnet50_fpn_v2": "FasterRCNN_ResNet50_FPN_V2_Weights",
}


def build_model(config: ModelConfig, num_classes: int) -> nn.Module:
    """``num_classes`` 是不含背景的类别数，预测头按 +1 构建。"""
    factory = getattr(torchvision.models.detection, config.name, None)
    if factory is None:
        raise ValueError(
            f"torchvision 没有检测模型 {config.name!r}，检查 torchvision 版本"
        )
    enum_name = WEIGHTS_ENUM[config.name]
    weights = None
    if config.pretrained:
        weights = getattr(torchvision.models.detection, enum_name).DEFAULT
    kwargs: dict[str, object] = {
        "weights": weights,
        "min_size": config.min_size,
        "max_size": config.max_size,
    }
    if weights is None:
        # torchvision 的构造函数默认会给骨干网加载 ImageNet 权重，
        # 不显式关掉会在离线机器上去下载并写缓存目录。
        kwargs["weights_backbone"] = None
    model = factory(**kwargs)
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes + 1)
    return model
