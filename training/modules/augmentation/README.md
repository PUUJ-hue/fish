# 水下算法模块（`aug`）

水下数据增强与处理算法的工作空间。**只改这个目录里的东西**，共享框架在 `training/src/fish_train/`（只读）。

## 边界

- **负责**：水下颜色/浑浊/反光/折射/低照度/遮挡增强算法、数据清洗与处理策略、增强数据集版本与 manifest、增强对其他模块指标影响的对照实验。
- **不负责**：训练引擎与超参数（共享框架）、二分类/分割任务的指标口径（各自模块）、推理侧实时增强（`model-service`）。

## 目录约定

```text
modules/augmentation/
├─ README.md              # 本文件
├─ configs/aug-NNN-*.yaml # 一实验一文件
└─ src/                   # 增强算子、清洗脚本、manifest 生成
```

- 结果目录：`runs/aug/<exp-id>/`（不入库）
- 数据版本：在 `docs/datasets/dataset-registry.md` **追加**新版本条目，不改已有条目
- 分支：`train/aug-<短名>`，直接从最新 `main` 开，PR 直对 `main`

## 两条接入路径

**路径 A：离线增强（默认，零代码耦合）**

用本模块 `src/` 下的脚本产出增强后的数据集版本 + `data.yaml` + manifest，二分类/分割模块的配置只引用数据路径和 Ultralytics 内置增强字段（`hsv_*`、`mosaic`、`mixup`、`copy_paste`、`fliplr`、`flipud`）。不需要改共享框架，也不会碰别人的文件。

**路径 B：在线增强钩子（需要协作，尚未实现）**

自研算子放进本模块 `src/`，由共享框架提供 `build_augmentation(config)` 钩子后接入。这类改动要走跨模块 PR（改 `training/src/fish_train/engine/`），必须由框架维护者和本模块主责共同 review。

> 当前共享框架**没有**增强钩子，配置只能通过 `AugmentConfig` 的内置字段控制。路径 B 落地前不要假设钩子存在。

## 处理范围

- 输入检查：尺寸、损坏图像、空标注、类别顺序、坐标范围
- 颜色：白平衡、HSV/亮度对比度、色偏校正、水体颜色模拟
- 成像扰动：模糊、噪声、反光、浑浊、局部遮挡、折射近似
- 几何：缩放、裁剪、翻转时同步变换框与掩码
- 数据策略：按视频/池塘/批次切分；增强只作用于训练集，验证/测试固定

## 评估要求

- 先有无增强 baseline 对照，再一次只加一个增强族（单变量）
- 每次记录增强参数、随机种子、数据集版本、样例图
- 分别报告对二分类（`dead_fish` 误报漏报）和分割（mask mAP）的影响
- 增强不等于真实效果，最终用养殖池固定样例视频复核

## 详细设计

- [水下数据增强与处理（aug）](../../../docs/design/modules/underwater-data-processing.md)
