---
name: fish-project-governance
description: Use when maintaining the fish repository, creating branches, writing Issues or PRs, reviewing ownership, onboarding or offboarding members, or preparing a release.
---

# Fish 项目维护

把每次协作变成可审查、可回退的仓库变更。先确认目标分支和影响模块，再写 Issue/分支/PR；不要把需求、模型实验或发布决定只留在聊天记录中。

## 工作规则

1. 先读 `README.md`、需求文档、详细设计和 `docs/team/project-governance.md` 中与任务相关的部分。
2. 如果是 clone 官方仓库，或从 fork 开始，都必须从最新 `main` 创建个人分支；禁止直接推送任何主分支。
3. 为一个明确目标创建分支：`feat/`、`fix/`、`model/`、`docs/` 或 `release/`；建议包含日期/姓名/工作目标。
4. Issue 写背景、目标、不包含内容、影响模块、验收条件、依赖和风险；能处理的人在 Issue 中认领。
5. 每项持续工作在 `docs/reports/YYYY-MM-DD-姓名-工作内容/` 创建 `工作报告.md`。
6. PR 写关联 Issue、改动范围、接口/数据/模型变化、验证证据、风险和回滚；最终由仓库维护者合并到 `main`。
7. 合并后验证验收条件，再关闭 Issue；没有证据不能因为 PR 合并就关闭问题。
8. 合并前检查敏感信息、大文件、文档同步、目标分支冲突和对应测试。

## 模块审查人

- 前端、后端、部署、测试：程鹏炜主审，并邀请一位额外审查人。
- 模型训练：潘宇恒、姜瀚镇、刘浩洋互审；涉及接口时邀请程鹏炜。
- 模型启用、密钥、生产配置：必须有明确回滚步骤。

## 成员迁入/迁出

迁入时授予最小权限，完成一次文档或测试类 PR 后再扩大模块权限；迁出时交接分支、Issue、模型版本、部署配置，撤销仓库/AutoDL/存储权限并轮换凭证。

## 不允许的做法

- 直接向 `main` 推送。
- 用 `force push` 覆盖别人分支。
- 把密码、私钥、Token、视频或大权重提交到 Git。
- 只说“效果更好”而不提供实验编号、数据集版本和验证证据。

完整模板在 [docs/team/project-governance.md](../../docs/team/project-governance.md) 和 `.github/`。
