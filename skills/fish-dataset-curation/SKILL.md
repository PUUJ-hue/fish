---
name: fish-dataset-curation
description: Use when selecting, downloading, collecting, annotating, versioning, splitting, quality-checking, or reporting fish and dead-fish datasets for the fish project.
---

# Fish 数据集选择与维护

不要把公开死鱼数据集直接当成真实养殖场测试集。先确认鱼种、视角、环境、标签定义、许可证和分布，再决定它用于 baseline、补充训练、验证还是最终测试。

## 推荐组合

- RAS-MortDB：优先评估为活鱼/死鱼检测主候选。
- dead_fish_dataset：作为死鱼补充候选；UAV/俯视角和水下相机要分层记录。
- pond underwater fish detection：作为水下活鱼、浑浊、遮挡、高密度场景补充；不能替代死鱼标签。
- 自采养殖场视频：作为最终验证和测试的核心来源。

完整来源、限制、标签建议和质量标准写在 [死鱼数据集选择规范](../../docs/datasets/dead-fish-dataset-selection.md)。下载前必须确认许可证和文件哈希。

## 数据流程

1. 记录来源、许可证、下载日期、哈希、鱼种、视角和环境。
2. 固定 `LIVE`、`SUSPECTED_DEAD`、`UNCERTAIN` 定义；不把模型预测反向当人工标签。
3. 按视频/池塘/拍摄批次切分 train、val、test，避免相邻帧泄漏。
4. 检查空标签、越界框、类别冲突、近重复图、轨迹冲突和场景分布。
5. 生成不可覆盖的数据集版本；实验和工作报告必须引用版本号。

## 报告和仓库流程

每次选择、下载、清洗、标注、划分或升级都在 `docs/reports/YYYY-MM-DD-姓名-工作内容/` 新建 `工作报告.md`，从个人分支提交并通过 PR 合并。原始视频、数据集压缩包、权重和凭证不得进 Git；仓库只保留清单、统计和校验值。

## 停止条件

如果许可证、标签定义、数据来源或测试切分无法确认，先创建 Issue 标记阻塞，不把该数据集混入训练或发布指标。
