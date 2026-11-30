---
name: fish-release-testing
description: Use when validating fish frontend, Spring Boot backend, Python inference, upload-to-report integration, deployment readiness, model release, rollback, or fixed-video acceptance.
---

# Fish 发布与测试

以固定样例视频验证“上传 → 任务 → 推理 → 回调 → 结果视频 → 报告”全过程。先确认结果和统计口径，再确认界面；失败时保留原始视频和结构化结果，不能用空报告伪装成功。

## 验证层次

- 前端：上传校验、状态展示、权限失败、播放器、报告、390/768/1440 宽度。
- 后端：权限、状态机、上传元信息、重复回调、重试/取消、报告统计。
- 模型：固定图片/视频、空结果、低清晰度、反光、遮挡、密集鱼群和疑似死鱼。
- 集成：真实或 stub 模型服务完成一次成功和一次失败任务。
- 发布：从零启动、健康检查、日志、配置、对象存储权限、回滚。

## 固定样例验收

每次模型或视频渲染变化至少保存：输入视频版本、模型版本、参数、输出视频、结果 JSON、报告摘要和验证时间。检查：

1. 视频可播放，时长和分辨率符合预期。
2. 画面中的框/掩码、当前帧数量和结构化结果一致。
3. 死鱼使用独立颜色或标签，报告单独计数。
4. 当前帧数量、轨迹数量和疑似死亡数量没有被混成一个指标。
5. 没有标定时大小单位为像素或相对值，不是厘米。
6. 失败任务有可读原因，重试产生新结果且不覆盖历史报告。

## 发布顺序

兼容数据库变更 → Spring Boot 后端 → Python 模型服务 → TypeScript 前端 → 固定样例视频验收。模型版本用状态切换，不覆盖旧权重；回滚时先停用新模型，再切回上一版本。

## PR 证据

PR 必须写验证命令和结果、样例文件位置、风险、回滚方式、配置变化和未完成事项。模型 PR 额外填写实验编号、数据集版本、权重哈希和指标限制。

详细验收标准在 [产品需求](../../docs/requirements/product-requirements.md)、[详细设计](../../docs/design/technical-design.md) 和 [团队规范](../../docs/team/project-governance.md)。
