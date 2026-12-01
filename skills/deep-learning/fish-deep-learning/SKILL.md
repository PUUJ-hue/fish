---
name: fish-deep-learning
description: Use for fish dataset preparation, live/dead fish classification, live fish segmentation, underwater augmentation, YOLO26 training baseline, hyperparameter tuning, evaluation, and inference contracts.
---

# Fish 深度学习模块（模型成员加载）

模型成员只需要在必加载的团队规范和文档规范之外加载本 skill，不需要加载前端、后端、测试或部署 skill。

## 分支怎么开（直连 main）

模型组成员的改动**直接从最新 `main` 开分支，PR 直接对 `main`**，不经过任何中转分支。

- 分支名带模块代号：`train/cls-<短名>`（二分类）、`train/seg-<短名>`（分割）、`train/aug-<短名>`（水下算法）；纯文档用 `docs/<短名>`。
- 合并顺序：个人分支 → `main`（仓库维护者合并）。
- `model/framework` 已**归档只读**：不再从它开分支，新工作不要往它推送；历史提交仍可查。
- 禁 force push；确需重写自己的实验分支，在 PR 里说明原因。

完整规则见 `required/fish-project-governance`。

## 三个模块（一人一个，按文件夹隔离）

模型工作分三个低耦合模块，一人一个初始主责，主责可变（以 Issue/PR 为准）。
**改代码只碰自己模块的文件夹**；共享框架只读，改动必须单独 PR。

| 代号 | 模块 | 工作空间 | 负责内容 | 初始主责建议 |
|---|---|---|---|---|
| `cls` | 活鱼死鱼二分类 | `training/modules/classification/` | 二分类配置、数据转换与校验、类别级指标、死鱼误报漏报、场景分层评估 | 刘浩洋（基线框架作者） |
| `seg` | 活鱼实例分割 | `training/modules/segmentation/` | 分割配置、掩码质量与后处理、box+mask 指标、分割结构与预训练权重 | 潘宇恒 |
| `aug` | 水下算法 | `training/modules/augmentation/` | 颜色/浑浊/反光/折射/低照度/遮挡增强、清洗与数据版本、对照实验 | 姜瀚镇 |

初始主责只是建议，最终以 Issue 认领为准；一个人可以参与多个模块，也可以交换。

### 共享框架（只读）

`training/src/fish_train/`（`config.py`、`labels.py`、`seed.py`、`envinfo.py`、`engine/`、`datasets/`）、`training/scripts/`、`training/tests/`、`training/configs/` 的基线配置属于三个模块的共同依赖，由框架维护者负责（当前为刘浩洋）。

- 其他模块**只读**；要改就单独开 PR，写明对另外两个模块的影响，并邀请对应主责 review。
- 类别契约固定：`live_fish`=0、`dead_fish`=1，由 `labels.py` 统一提供，`data.yaml` 的 `names` 必须一致。
- 死鱼**永远不输出掩码**；分割只在 `live_fish` 上有监督。

## 怎么避免互相覆盖

1. **配置一实验一文件**：`modules/<classification|segmentation|augmentation>/configs/<cls|seg|aug>-NNN-<名>.yaml`。禁止往别人的 yaml 里追加内容。
2. **结果目录按模块前缀**：`runs/<cls|seg|aug>/<exp-id>/`，不要写进别人的 run 目录。
3. **实验记录一实验一文件**：`docs/model/EXP-NNN-<短名>.md`，写明模块代号、数据集版本、配置路径和命令。
4. **数据版本只追加**：`docs/datasets/dataset-registry.md` 登记新版本，不改已有条目；增强产物登记为新版本或 manifest。
5. **不跨目录改代码**：需要别人配合就在 Issue 里说，由主责改，不要直接 edit 对方文件夹。
6. **共享框架单独 PR**：动 `config.py`、`labels.py`、`engine/`、`datasets/` 时，一个 PR 只做这一件事。

## 模块详细设计

- `docs/design/modules/model-image-understanding.md`（总模块）
- `docs/design/modules/live-dead-classification.md`（`cls`）
- `docs/design/modules/live-fish-segmentation.md`（`seg`）
- `docs/design/modules/underwater-data-processing.md`（`aug`）
- `docs/design/modules/model-training-strategy.md`（共享框架与调参规范）
- `docs/design/modules/dead-fish-recognition.md`（历史，已并入 `cls`）

## 数据集和标签

- 优先评估带活鱼/死鱼标签的 RAS-MortDB（二分类基线数据源）；UAV 死鱼数据只作补充；水下掩码数据用于分割；团队自采视频是最终验证来源。
- 标签至少区分 `LIVE`、`SUSPECTED_DEAD`、`UNCERTAIN`；静止、遮挡或跟踪丢失不能直接标成死亡。
- 按视频、池塘或拍摄批次切分 train/val/test，防止相邻帧泄漏。
- 数据下载、清洗、标注和升级都要登记版本、许可证、哈希、统计和工作报告。

## AutoDL 实验

1. Conda `fish-py310`、Python 3.10，记录 GPU、CUDA、PyTorch 和依赖版本。
2. 先跑通固定 seed、固定数据集版本和样例视频的基线（`cls` 的 EXP-001 已建立二分类基线）。
3. 超参与策略实验一次只改一个主要变量，配置单独成文件；跨模块对比要固定其他变量。
4. `aug` 的增强实验必须与无增强基线对照，并同时报告二分类和分割指标的影响。
5. `cls` 报告分别给出活鱼/死鱼 precision、recall、误报、漏报和场景分层；`seg` 报告 box 与 mask 指标。
6. 记录指标、推理速度、显存、权重 SHA256 和固定样例；smoke 只能证明链路通，不能当效果结论。

## 推理交付

- 训练和 GPU 推理保留 Python/PyTorch；业务 API、任务编排和前端用 TypeScript。
- 结果契约包含 `schemaVersion`、`jobId`、`attemptId`、`timestampMs`、类别、置信度、坐标、`trackId`、健康状态和大小单位。
- 可变帧率视频用媒体真实时间戳；不能只用 `frameIndex / fps`。
- 没有标定时只输出像素或相对大小；不输出厘米或真实体积。
- 疑似死鱼必须独立颜色并带“疑似/待复核”文案。
- 推理产物按任务和 attempt 独立保存，不覆盖历史结果。

详细内容：`docs/datasets/`、`docs/model/`、`docs/design/model-service-protocol.md`、`docs/design/technical-design.md`。
