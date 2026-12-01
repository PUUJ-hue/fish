# 模型训练/图像识别总模块详细设计

## 1. 模块定位

本模块负责从养殖鱼类图像或视频帧中得到可供后端和视频渲染使用的检测、分割、健康状态和尺寸基础结果。训练工程统一位于 `training/`，模型训练和 GPU 推理使用 Python/PyTorch；业务 API 不复制训练代码。

总模块下只分**三个低耦合模块，每个模块一个文件夹**，一人一个初始主责（可变更）：

| 代号 | 模块 | 工作空间 | 负责内容 | 详细设计 |
|---|---|---|---|---|
| `cls` | 活鱼死鱼二分类 | `training/modules/classification/` | 二分类（`task: detect`）配置、数据转换与校验、类别级指标、误报漏报、场景分层 | [live-dead-classification.md](./live-dead-classification.md) |
| `seg` | 活鱼实例分割 | `training/modules/segmentation/` | 分割（`task: segment`）配置、掩码质量与后处理、box+mask 指标、结构与预训练权重 | [live-fish-segmentation.md](./live-fish-segmentation.md) |
| `aug` | 水下算法 | `training/modules/augmentation/` | 颜色/浑浊/反光/折射/低照度/遮挡增强、清洗与数据版本、对照实验 | [underwater-data-processing.md](./underwater-data-processing.md) |

三个模块只改自己的文件夹，共享框架只读。

## 2. 目录与归属

```text
training/
├─ modules/                       # 三个模块的工作空间，按文件夹隔离
│  ├─ classification/             # cls：二分类（已有 exp-001 基线）
│  ├─ segmentation/               # seg：分割（已有 exp-002 基线）
│  └─ augmentation/               # aug：水下算法
├─ configs/                       # 共享基线配置（exp-001 / exp-002 / smoke）
├─ scripts/                       # 共享入口（train/evaluate/export/run_all）
├─ src/fish_train/                # 共享框架（只读，由框架维护者负责）
│  ├─ config.py labels.py seed.py envinfo.py
│  ├─ engine/                     # train / evaluate / export / run
│  └─ datasets/                   # RAS-MortDB 等数据转换
├─ tests/                         # 共享框架测试
└─ runs/<cls|seg|aug>/<exp-id>/   # 结果目录（不入库）
```

共享框架由框架维护者（当前为刘浩洋，`training/` 框架作者）负责；`cls`/`seg`/`aug` 只读，要改必须单独 PR。

## 3. 统一输入和输出边界

输入至少记录：

- 图像或视频帧路径、宽度、高度和媒体时间戳；
- 数据集名称、版本、许可证、划分方式和来源（`aug` 产出的增强版本也要登记）；
- 可用的 `live_fish`、`dead_fish`、`UNCERTAIN` 等标签或状态；
- 水下场景属性，如浑浊、反光、低照度、遮挡和密集鱼群。

模型结果统一遵循推理契约，至少包含 `schemaVersion`、`jobId`、`attemptId`、`timestampMs`、类别、置信度、坐标、可选 `trackId`、健康状态和大小单位。没有标定时只能输出像素或相对大小。

## 4. 共同训练流程

1. 固定数据集版本、类别字典（`live_fish`=0、`dead_fish`=1，由 `labels.py` 统一提供）、切分方式、随机种子和固定样例。
2. 先用共享框架跑通 smoke 与真实数据前置检查。
3. 每次只改变一个主要变量；配置放本模块 `configs/`，命令和结果写入实验记录。
4. 顺序：各自模块的基线 → 单变量实验 → 跨模块对照（固定其他变量）。
5. 评估检测/分割指标、类别级表现、死鱼误报漏报、场景分层、速度、显存和结果视频可读性。
6. 导出权重、SHA256、评估 JSON 和固定样例结果；不把权重、数据集或视频提交到 Git。

## 5. 模块协作规则

- 每项工作在 Issue/PR 写明模块代号（`cls`/`seg`/`aug`）、初始主责、协作人和交付物。
- 初始主责负责推进当前迭代，不是永久负责人；人员和模块可以在 Issue 中调整。
- 改共享框架（`config.py`、`labels.py`、`engine/`、`datasets/`、`scripts/`）必须单独 PR，说明对另外两个模块的影响，并由框架维护者 review。
- 防覆盖：配置一实验一文件、结果目录按模块前缀、实验记录一实验一文件，禁止改写别人的配置、run 目录和数据版本。
- 分支 `train/<cls|seg|aug>-<短名>` 直接从 `main` 开、PR 直对 `main`；`model/framework` 已归档只读。
- 不设置人工标注专门岗位；已有标签的格式核验、数据版本和质量检查必须记录。

## 6. 主要不包含内容

- 训练工程不负责视频解码、跟踪和带框视频最终渲染；这些由 `services/model-service` 负责（协议见 [模型服务任务协议](../model-service-protocol.md)）。
- 训练工程不负责账号、任务、报告页面和对象存储；这些由 TypeScript 应用负责。
- 没有真实数据和固定样例视频时，smoke 指标只能证明链路可运行，不能作为模型效果结论。

## 7. 关联设计

- [活鱼死鱼二分类（cls）](./live-dead-classification.md)
- [活鱼实例分割（seg）](./live-fish-segmentation.md)
- [水下算法（aug）](./underwater-data-processing.md)
- [共享训练框架与调参规范](./model-training-strategy.md)
- [历史：死鱼识别](./dead-fish-recognition.md)（已并入 `cls`）
- [模型服务任务协议](../model-service-protocol.md)
- [总体技术设计](../technical-design.md)
