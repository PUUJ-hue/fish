---
name: fish-project-governance
description: Use for every fish repository task that creates or changes an Issue, branch, work report, commit, pull request, review, or release decision.
---

# Fish 团队规范（所有成员必加载）

这是所有成员都要加载的唯一工作流 skill。它不规定前端、后端或模型怎么实现，只规定如何把工作放进共享仓库。

## 必须执行

1. 先创建或更新 Issue，写背景、目标/非目标、影响模块、验收条件、依赖和风险。
2. 从最新 `main` 创建个人分支；clone 官方仓库或 fork 后都不能直接推送 `main`。
3. 为本次工作创建 `docs/reports/YYYY-MM-DD-姓名-工作内容/工作报告.md`。
4. 使用 Conventional Commit，PR 关联 Issue，写验证命令和结果。
5. 邀请对应模块成员 Review；由仓库维护者合并 `main`，验证后关闭 Issue。

## 分支示例

```text
feat/123-video-upload
model/124-dead-fish-baseline
docs/125-dataset-report
```

## 禁止事项

- 直接推送 `main` 或把多人工作混在一个分支。
- 提交密码、Token、SSH 私钥、用户视频、数据集压缩包或模型权重。
- 没有实验编号、数据集版本或命令结果就声称模型/功能已验证。
- 用外部文档平台替代本仓库的需求、设计、实验和工作报告。

详细规则和模板：`docs/team/project-governance.md`、`docs/reports/README.md`、`.github/`。
