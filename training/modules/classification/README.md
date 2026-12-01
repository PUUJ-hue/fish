# 二分类模块（`cls`）

活鱼/死鱼二分类任务的工作空间。**只改这个目录里的东西**，共享框架在 `training/src/fish_train/`（只读）。

## 边界

- **负责**：`live_fish` / `dead_fish` 二分类的配置、数据转换与校验、类别级指标、死鱼误报漏报、场景分层评估、实验记录。
- **不负责**：分割任务（`modules/segmentation/`）、水下增强算法（`modules/augmentation/`）、共享训练引擎（`training/src/fish_train/`）、推理服务和视频渲染。

## 已有基础（刘浩洋已提交）

- 训练框架：`training/src/fish_train/`（配置校验、训练/评估/导出、数据转换、CPU smoke 测试）
- 二分类基线配置：[`configs/exp-001-ras-mortdb.yaml`](./configs/exp-001-ras-mortdb.yaml)（`task: detect`，`live_fish`=0 / `dead_fish`=1）
- 实验记录：`docs/model/EXP-001-RAS-MortDB-baseline.md`

基线是后续所有对照实验的参照，改动它要单独 PR 并说明影响。

## 目录约定

```text
modules/classification/
├─ README.md              # 本文件
├─ configs/cls-NNN-*.yaml # 一实验一文件，禁止追加到别人的配置
└─ src/                   # 可选：本模块专属的指标与分层评估（不放通用训练逻辑）
```

- 结果目录：`runs/cls/<exp-id>/`（不入库）
- 实验记录：`docs/model/EXP-NNN-<短名>.md`，写明模块代号 `cls`
- 分支：`train/cls-<短名>`，直接从最新 `main` 开，PR 直对 `main`

## 评估要求

1. 类别级：`live_fish`、`dead_fish` 各自的 precision / recall / F1 / mAP50 / mAP50-95。
2. 死鱼专项：误报（活鱼判死）、漏报（死鱼判活）、阈值权衡。
3. 场景分层：清晰/浑浊、正常/反光、高/低照度、稀疏/密集。
4. 口径：当前帧死鱼数与视频内死鱼数（轨迹去重）分开统计。
5. smoke 只证明链路通，不能当效果结论。

## 详细设计

- [活鱼死鱼二分类（cls）](../../../docs/design/modules/live-dead-classification.md)
- [历史：死鱼识别](../../../docs/design/modules/dead-fish-recognition.md)
