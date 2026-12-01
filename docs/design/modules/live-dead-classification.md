# 活鱼死鱼二分类模块详细设计（`cls`）

## 1. 目标和边界

目标是识别视频帧里的活鱼 `live_fish` 与死鱼 `dead_fish`，输出检测框、类别置信度和健康状态，为视频高亮、死鱼计数和报告摘要提供输入。

- **负责**：二分类（`task: detect`）配置、数据转换与校验、类别级与场景分层指标、死鱼误报漏报、二分类实验记录。
- **不负责**：实例分割（`seg`）、水下增强算法（`aug`）、共享训练框架与调参规范（`training/src/fish_train/`、[model-training-strategy.md](./model-training-strategy.md)）、跟踪与带标注视频渲染（`model-service`）。
- **首版不做**：死鱼掩码（没有公开掩码数据，也不要求标注）、鱼类品种细分类、时序死亡判定。

工作空间：`training/modules/classification/`。初始主责建议：刘浩洋（已提交基线框架与 EXP-001）；主责可变，以 Issue 认领为准。

## 2. 已有基础（刘浩洋已提交）

- 训练框架：`training/src/fish_train/`（配置校验、训练/评估/导出、数据转换、CPU smoke 测试）
- 二分类基线配置：`training/configs/exp-001-ras-mortdb.yaml`（`task: detect`，`live_fish`=0 / `dead_fish`=1，输入 416）
- 基线实验记录：`docs/model/EXP-001-RAS-MortDB-baseline.md`（RAS-MortDB v1.0.0，4090，mAP 与权重哈希见记录）
- 二分类基线是后续所有对照实验的参照，**改动基线要单独 PR 并说明影响**。

## 3. 数据与类别契约

- 类别固定 `live_fish`（0）、`dead_fish`（1），顺序由 `labels.py` 统一提供，`data.yaml` 的 `names` 必须一致。
- RAS-MortDB 原始标注的类别索引映射由 `labels.py` 的 `RAS_MORTDB_SOURCE_TO_TARGET` 提供；**0/1 对应关系必须先抽图核对**，不能按字母序假定。
- RAS-MortDB 等带死鱼/活鱼标签的数据用于识别基线；其他水下数据用于补充活鱼场景和域差异。
- 按视频、池塘或拍摄批次划分数据，保留空标注负样本，并检查源图键泄漏。
- 不设固定人工标注岗位；新增本地数据或复核疑似死鱼时，在 Issue 中记录来源、版本、复核规则和统计。

## 4. 目录与配置

```text
training/modules/classification/
├─ README.md
├─ configs/cls-NNN-*.yaml     # 一实验一文件；基线沿用 exp-001
└─ src/                       # 可选：类别级指标、分层评估
```

- 结果目录：`runs/cls/<exp-id>/`（不入库）
- 实验记录：`docs/model/EXP-NNN-<短名>.md`，写明模块代号 `cls`
- 分支：`train/cls-<短名>`，直接从最新 `main` 开，PR 直对 `main`

## 5. 二分类口径

- 用 `task: detect` 两类检测，输出框 + 类别 + 置信度；死鱼不输出掩码。
- 健康状态至少区分 `LIVE`、`SUSPECTED_DEAD`、`UNCERTAIN`；静止、遮挡、跟踪丢失不能直接判为死亡。
- 低置信度结果进入 `UNCERTAIN`，不直接计入确定死亡数。
- “当前帧死鱼数”和“视频内死鱼数（轨迹去重）”必须分开统计，报告里写口径说明。
- 结果至少包含：类别、置信度、框、`timestampMs`、可选 `trackId`、健康状态、状态置信度和 `needsReview`。

## 6. 评估要求

1. 类别级指标：分别给 `live_fish` 和 `dead_fish` 的 precision、recall、F1、`mAP50`、`mAP50-95`。
2. 死鱼专项：误报（活鱼判死）、漏报（死鱼判活）、按置信度阈值的权衡曲线。
3. 场景分层：静止活鱼、遮挡鱼、低照度、反光、浑浊、密集鱼群、空帧。
4. 设置人工复核阈值，低置信度进 `UNCERTAIN`，不直接计入确定死亡数。
5. 固定样例视频验证高亮颜色、时间戳、数量口径与报告汇总一致。
6. smoke 只证明链路通，报告里必须与真实数据结果分开。

## 7. 验收口径

- `cls-NNN` 配置能在干净环境跑通 smoke 与真实数据前置检查。
- 报告同时包含两类别的类别级指标、死鱼误报漏报和场景分层结果。
- 结论可追溯到配置、命令、数据集版本和固定样例。
- 不改共享框架就能完成上述实验；需要加指标输出等能力时走跨模块 PR。

## 8. 风险与后续

- 死鱼样本偏少和域差异会让 recall 虚高或虚低，必须报告样本量与来源。
- 静止活鱼与死鱼视觉上接近，稳定判定需要时序信息，属于推理服务侧（`model-service`）的后续工作。
- 旧文档 [dead-fish-recognition.md](./dead-fish-recognition.md) 已并入本模块，仅作历史参考。
