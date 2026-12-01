---
name: fish-deep-learning
description: Use for fish dataset selection, dead-fish labels, AutoDL training, baseline experiments, underwater augmentation, model evaluation, inference contracts, tracking, or annotated-video generation.
---

# Fish 深度学习模块（模型成员加载）

模型成员只需要在必加载的团队规范和文档规范之外加载本 skill，不需要加载前端、后端、测试或部署 skill。

## 分支怎么开

本组三人（潘宇恒、姜瀚镇、刘浩洋）的改动**从 `model/framework` 开分支，不从 `main` 开**。

- `model/framework` 是模型组共享基线：训练框架、数据契约、评估口径都在这条线上。
- 个人分支命名：`model/exp-00X-短名`（实验）、`docs/短名`（数据与报告）、`fix/短名`（缺陷）。
- 合并顺序：个人分支 → `model/framework`（模型组内评审）→ 由仓库维护者合并 `main`。
- 要改共享基线本身，就在 `model/framework` 上提交，并在 PR 里说明影响。

完整规则见 `required/fish-project-governance`。

## 数据集和标签

- 优先评估带活鱼/死鱼标签的 RAS-MortDB；UAV 死鱼数据只能作为补充；水下池塘数据主要用于活鱼/水下场景补充。
- 团队自采视频是最终验证和测试的核心来源。
- 标签至少区分 `LIVE`、`SUSPECTED_DEAD`、`UNCERTAIN`；静止、遮挡或跟踪丢失不能直接标成死亡。
- 按视频、池塘或拍摄批次切分 train/val/test，防止相邻帧泄漏。
- 数据下载、清洗、标注和升级都要登记版本、许可证、哈希、统计和工作报告。

## 模块和分工

模型成员共同维护一个“模型训练/图像识别总模块”，下设两个业务子模块：

- 正常鱼类分割：`live_fish` 的检测/实例分割、掩码质量和大小基础。
- 死鱼识别：`dead_fish` 的检测/识别、`LIVE`/`SUSPECTED_DEAD`/`UNCERTAIN` 状态、误报漏报和复核口径。

训练策略与超参数、水下数据增强与处理、评估与推理交付是横向能力，任何模型成员都可以认领或协作。刘浩洋已经提交 `training/` 的 YOLO26 共享 baseline 框架，但这不代表后续业务模块永久归他负责。

具体分工以 Issue/PR 为准，每项工作写明 `业务模块`、`横向能力`、`初始主责`、`协作人` 和 `交付物`。主责可以调整，一个人可以参与多个模块，多个成员也可以共同维护一个模块。人工标注不作为固定岗位；只要求登记数据来源、已有标签格式、版本、划分和质量检查。

模块详细设计：

- `docs/design/modules/model-image-understanding.md`
- `docs/design/modules/live-fish-segmentation.md`
- `docs/design/modules/dead-fish-recognition.md`
- `docs/design/modules/model-training-strategy.md`
- `docs/design/modules/underwater-data-processing.md`

## AutoDL 实验

1. 使用 Conda `fish-py310`、Python 3.10，记录 GPU、CUDA、PyTorch 和依赖版本。
2. 先建立固定 seed、数据集版本、评估脚本、输入尺寸和样例视频的 baseline。
3. 依次实验学习率、epoch、batch size、weight decay、image size 等超参数。
4. 再实验 EMA、Cosine 退火、warmup、CutMix、MixUp 和水下颜色/浑浊/反光增强。
5. 最后再评估模型结构、融合和导出；每次只改变一个主要变量。
6. 记录检测/分割指标、死鱼误报漏报、场景分层结果、推理速度、显存、权重哈希和固定视频。

## 推理交付

- 模型训练和 GPU 推理保留 Python/PyTorch 环境；业务 API、任务编排和前端使用 TypeScript。
- 结果契约包含 `schemaVersion`、`jobId`、`attemptId`、`timestampMs`、类别、置信度、坐标、`trackId`、健康状态和大小单位。
- 可变帧率视频使用媒体真实时间戳；不能只用 `frameIndex / fps`。
- 没有标定时只能输出像素或相对大小；不能输出厘米或真实体积。
- 标注视频中的疑似死鱼必须使用独立颜色并带“疑似/待复核”文案。
- 推理输出按任务和 attempt 独立保存，不覆盖历史结果。

详细内容：`docs/datasets/`、`docs/model/`、`docs/design/technical-design.md`。
