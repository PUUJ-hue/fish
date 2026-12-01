# 分割模块（`seg`）

活鱼实例分割的**接口实现**。本模块是一个独立文件夹，只暴露 `api.py` 里的接口，
其它模块不 import 这里，跨模块动作由 `training/control/run.py` 调度。

**主责（初始建议）：刘浩洋。** 与二分类模块共用同一套框架（`modules/classification/fish_train`）和接口形状，只是 `task: segment`、数据和指标不同。

## 接口（`api.py`）

| 符号 | 作用 |
|---|---|
| `MODULE` / `TITLE` / `OWNER` / `TASK` | 模块元信息（`task: segment`） |
| `describe()` | 返回元信息与默认配置路径 |
| `load_config(path=None, overrides=None)` | 解析配置，支持 `key=value` 覆盖 |
| `train(config)` | 训练，返回 run 目录、权重哈希和指标摘要（含 box/mask） |
| `evaluate(config, weights, split=None)` | 评估 |
| `export(weights, output=None, **kwargs)` | 导出 ONNX |

```powershell
python training/control/run.py --module seg --action describe
python training/control/run.py --module seg --action dry-run
python training/control/run.py --module seg --action train --config training/modules/segmentation/segmentation/configs/exp-002-usis10k-seg.yaml
```

## 边界

- **负责**：分割配置、掩码质量与后处理、box+mask 指标、分割结构与预训练权重选择、实验记录。
- **不负责**：二分类（`modules/classification/`）、水下数据（`modules/underwater/`）、框架包（`modules/classification/fish_train/`）、跟踪与结果视频渲染（`model-service`）。

## 已有基础

- 框架：`training/modules/classification/fish_train/`（本模块内）（`task: segment` 复用同一套训练/评估/导出循环）——**只读**
- 基线配置：`training/modules/segmentation/segmentation/configs/exp-002-usis10k-seg.yaml`（单类 `live_fish`，公开水下掩码数据 USIS10K 一类）
- 死鱼没有公开掩码数据，也没有标注要求，**死鱼永远不输出掩码**

## 目录约定

```text
modules/segmentation/
├─ README.md
├─ api.py                  # 唯一对外接口
├─ configs/seg-NNN-*.yaml  # 本模块新实验；一实验一文件
└─ src/                   # 可选：掩码质量检查、后处理
```

- 结果目录：`runs/seg/<exp-id>/`（不入库）
- 实验记录：`docs/model/EXP-NNN-<短名>.md`，写明模块代号 `seg`
- 分支：`train/seg-<短名>`，直接从最新 `main` 开，PR 直对 `main`

## 评估要求

1. 同时记录 box 与 mask 的 mAP50、mAP50-95、precision、recall。
2. 类别级结果（当前只有 `live_fish`，后续细分品种要另开模块）。
3. 场景分层：低照度、反光、浑浊、遮挡、密集鱼群。
4. 掩码坐标必须与原始帧尺寸一致；没有标定时大小只用像素或相对单位。
5. 固定样例：分割结果图或视频关键帧，smoke 指标不能当现场效果。

## 详细设计

- [活鱼实例分割（seg）](../../../docs/design/modules/live-fish-segmentation.md)
