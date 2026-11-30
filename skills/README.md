# Fish 团队共享 Skills

这些 skills 是仓库内的团队工作说明，适合复制到团队成员的 Codex skills 目录后使用。它们只描述项目约束和操作顺序，不包含业务实现代码。

推荐加载顺序：先加载 `fish-project-governance`，再加载与当前任务直接相关的模块 skill；需求、设计和工作报告继续写入本仓库，不在外部文档平台另建一份。

| Skill | 适用场景 |
|---|---|
| `fish-project-governance` | 分支、Issue、PR、成员迁入迁出、数据安全和发布记录 |
| `fish-frontend` | TypeScript 前端页面、API client、视频播放器和报告页面 |
| `fish-backend` | Spring Boot 账号、上传、任务、报告、管理员接口 |
| `fish-video-analysis` | Python 推理服务、模型协议、视频叠加和结果口径 |
| `fish-model-training` | AutoDL、Conda Python 3.10、baseline、实验和水下增强 |
| `fish-dataset-curation` | 死鱼/活鱼数据集选择、采集、标注、版本和质量检查 |
| `fish-release-testing` | 联调、固定样例视频验收、部署、回滚和发布检查 |

## 安装建议

将所需 skill 目录复制到宿主的 skills 目录，并保持目录名与 `SKILL.md` 的 `name` 一致。团队可以先安装 `fish-project-governance`，再按承担的模块安装其他 skill。完整的 Fork/clone、个人分支、Issue、报告和 PR 流程见仓库根目录 [README.md](../README.md)。

## 共同约束

- 需求、设计、接口 schema 或实验记录发生变化时，先更新文档再写实现。
- 每项持续工作都在 `docs/reports/YYYY-MM-DD-姓名-工作内容/` 建立工作报告目录。
- fork 或 clone 后都从个人分支提交，Issue 负责记录问题，PR 负责审查和合并，不能直接推送主分支。
- 任何外部写操作（推送、发布、切换默认模型、删除数据）必须在任务范围内，并在 PR 或 Issue 中留下证据。
- 不提交密码、SSH 私钥、Token、用户视频、数据集压缩包和未授权权重。
