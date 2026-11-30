---
name: fish-testing-deployment
description: Use only for fish integration testing, fixed-video acceptance, TypeScript application deployment, Python GPU Worker deployment, monitoring, rollback, or release verification.
---

# Fish 测试与部署（程鹏炜加载）

覆盖前端、TypeScript API、Python GPU Worker、对象存储和端到端发布。模型成员不需要加载本 skill。

## 必测场景

- 上传到报告：上传 → 任务 → Worker → 回调 → 标注视频 → 报告。
- 视频异常：可变帧率、损坏文件、无音频、旋转元数据、长视频、转码失败。
- 安全：越权访问、伪造 MIME、超大文件、路径穿越、重复请求和过期下载地址。
- 模型回归：固定样例、空结果、低照度、反光、遮挡、密集鱼群和疑似死鱼。

## 部署规则

业务 Web/API 使用 TypeScript；Python GPU Worker 单独部署。API 和 Worker 不共享本地路径，只通过对象存储 URI/键和任务消息传递文件。发布前执行小样本端到端冒烟测试，回滚时不覆盖原始视频和历史报告。
