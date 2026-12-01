# 分割模块（`seg`）

活鱼实例分割任务的工作空间。**只改这个目录里的东西**，共享框架在 `training/src/fish_train/`（只读）。

## 边界

- **负责**：`live_fish` 的检测 + 实例分割配置、掩码质量、分割评估口径、分割模型结构与预训练权重选择、实验记录。
- **不负责**：死鱼识别与二分类（`modules/classification/`）、水下增强算法（`modules/augmentation/`）、跟踪与结果视频渲染（`model-service`）。

## 已有基础

- 分割基线配置：[`configs/exp-002-usis10k-seg.yaml`](./configs/exp-002-usis10k-seg.yaml)（`task: segment`，单类 `live_fish`，公开水下掩码数据 USIS10K 一类）
- 死鱼没有公开掩码数据，也没有标注要求，**死鱼永远不输出掩码**

## 目录约定

```text
modules/segmentation/
├─ README.md              # 本文件
├─ configs/seg-NNN-*.yaml # 一实验一文件
└─ src/                   # 可选：本模块专属的掩码质量检查、后处理
```

- 结果目录：`runs/seg/<exp-id>/`（不入库）
- 实验记录：`docs/model/EXP-NNN-<短名>.md`，写明模块代号 `seg`
- 分支：`train/seg-<短名>`，直接从最新 `main` 开，PR 直对 `main`

## 评估要求

1. 同时记录 box 与 mask 的 mAP50、mAP50-95、precision、recall。
2. 类别级结果（当前只有 `live_fish`，后续细分品种要单独开模块）。
3. 场景分层：低照度、反光、浑浊、遮挡、密集鱼群。
4. 掩码坐标必须与原始帧尺寸一致；没有标定时大小只用像素或相对单位。
5. 固定样例：分割结果图或视频关键帧，smoke 指标不能当现场效果。

## 详细设计

- [正常鱼类分割](../../../docs/design/modules/live-fish-segmentation.md)
