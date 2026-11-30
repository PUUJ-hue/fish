---
name: fish-model-training
description: Use when preparing AutoDL training, Conda Python 3.10 environments, fish datasets, baselines, hyperparameter experiments, training strategies, underwater augmentation, model comparison, or reproducible model delivery.
---

# Fish 模型训练

所有训练结果必须能由“代码 commit + 数据集版本 + 环境 + 启动命令 + 参数 + 权重哈希”复现。先建立可运行 baseline，再一次只改一个主要变量；不要用没有数据版本和固定测试集的单次结果决定模型。

## 环境

- AutoDL 上使用 Conda 环境 `fish-py310`。
- Python 3.10；记录 GPU、CUDA、PyTorch 和依赖版本。
- 训练、评估、导出和固定样例推理都使用可复制命令。
- 不把数据集、权重、服务器密码或 SSH 文件提交到仓库。

## 数据流程

1. 先固定鱼类类别、健康/疑似死亡定义和标注格式。
2. 按视频、池塘或拍摄批次切分 train/val/test，不能把同一视频的相邻帧随机分散到多个集合。
3. 为原始数据、清洗数据和标注数据分别记录版本、来源、许可证、数量和异常样本。
4. 单独记录浑浊、反光、低照度、折射、遮挡和密集鱼群覆盖情况。

死鱼数据集必须单独记录来源和视角。优先评估带活鱼/死鱼标签的 RAS-MortDB，再用 UAV 死鱼数据和水下活鱼数据补充；公开数据不能替代自采养殖场测试集。详细候选和限制见 [数据集选择规范](../../docs/datasets/dead-fish-dataset-selection.md)。

## 实验顺序

1. baseline：固定种子、输入尺寸、评估脚本、阈值和样例视频。
2. 超参数：学习率、epoch、batch size、weight decay、image size 等。
3. 训练策略：EMA、warmup、Cosine 退火等。
4. 数据处理：CutMix、MixUp、颜色/对比度/模糊、反光和水下折射增强。
5. 模型调整：结构替换、打分、融合或导出优化；只有明确业务收益时才增加复杂度。

每项实验填写 `docs/model/experiment-record-template.md`，至少记录实验编号、基线、唯一主要变量、数据集版本、命令、指标、速度、显存和结论。

数据集下载、清洗、标注和版本升级另建 `docs/reports/YYYY-MM-DD-姓名-工作内容/工作报告.md`，从个人分支提交 PR，不直接推送主分支。

## 评估口径

同时查看检测/分割指标、类别级表现、疑似死鱼误报/漏报、不同水下场景表现、推理速度、显存和结果视频可读性。不能只因为一个准确率或 mAP 数字上升就替换线上模型。

## 交付候选模型

- 权重有 SHA256，模型名称和版本唯一。
- 类别、输入尺寸、预处理、阈值和后处理已记录。
- 固定样例视频输出可播放，结果 JSON 符合接口 schema。
- 已说明真实尺寸是否有标定；没有标定时只能输出像素或相对大小。
- 由另一位模型成员审查，涉及推理接口时再由后端负责人审查。
