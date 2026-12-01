---
name: fish-project-governance
description: Use for every fish repository task that creates or changes an Issue, branch, work report, commit, pull request, review, or release decision.
---

# Fish 团队规范（所有成员必加载）

这是所有成员都要加载的唯一工作流 skill。它不规定前端、后端或模型怎么实现，只规定如何把工作放进共享仓库。

## 必须执行

1. 先创建或更新 Issue，写背景、目标/非目标、影响模块、验收条件、依赖和风险。
2. 从目标基线分支创建个人分支；clone 官方仓库或 fork 后都不能直接推送 `main`。
3. 每项涉及模块的工作都要维护对应模块详细设计：在 `docs/design/modules/` 新建或更新设计文件，写清工作目标、不做项、边界、输入输出、依赖和验收标准。
4. 为本次工作创建 `docs/reports/YYYY-MM-DD-姓名-工作内容/工作报告.md`，并在报告和 PR 中写明 `业务模块`、`横向能力`、`初始主责`、`协作人` 和 `对应详细设计`。
5. 工作报告必须附验证截图：PNG 优先，与 `工作报告.md` 放在同一个工作目录；没有现成截图时提醒维护者或让 Agent 协助截图。
6. 使用 Conventional Commit，PR 关联 Issue，写验证命令和结果，并在 PR 中列出截图路径。
7. 邀请对应模块成员 Review；由仓库维护者合并 `main`，验证后关闭 Issue。

## 模块与分工

- 模型工作统一归入“模型训练/图像识别总模块”，下设两个业务子模块：正常鱼类分割、死鱼识别。
- 训练策略与超参数、水下数据增强与处理、评估与推理交付是横向能力，任何模型成员都可以认领或协作。
- 初始主责只是当前迭代的协调人，不是永久职责；人员、模块和协作关系可以在 Issue 评论或新 PR 中变更。
- 一个人可以同时参与多个模块，多个成员也可以共同维护一个模块；不设人工标注固定岗位，只登记数据来源、标签格式、版本、划分和质量检查。

## 分支基线（模型组）

模型组三人（潘宇恒、姜瀚镇、刘浩洋）的改动**一律从 `model/framework` 开分支，不从 `main` 开**。

- `model/framework`：模型组共享基线，由模型负责人维护，定期从 `main` 同步。
- 个人分支：从 `model/framework` 拉，命名 `model/<实验编号或任务>`、`docs/<scope>-<短名>`、`fix/<scope>-<短名>`。
- 需要改共享基线本身（框架、数据契约、评估口径）时，也在 `model/framework` 上提交并写清原因。
- 合并顺序：个人分支 → `model/framework`（模型组内评审）→ `main`（仓库维护者）。
- 非模型组的工作仍按默认规则从 `main` 开分支。

## 分支示例

```text
# 模型组：基于 model/framework
model/exp-001-ras-mortdb
model/exp-002-usis10k-seg
docs/ras-mortdb-dataset-report

# 其他模块：基于 main
feat/123-video-upload
docs/125-api-contract
```

## 禁止事项

- 直接推送 `main` 或把多人工作混在一个分支。
- 提交密码、Token、SSH 私钥、用户视频、数据集压缩包或模型权重。
- 没有实验编号、数据集版本或命令结果就声称模型/功能已验证。
- 截图上传前必须遮挡密码、Token、私钥、用户隐私、签名 URL 和内部地址；不能为了截图提交敏感信息。
- 用外部文档平台替代本仓库的需求、设计、实验和工作报告。

详细规则和模板：`docs/team/project-governance.md`、`docs/reports/README.md`、`.github/`。
