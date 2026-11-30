---
name: fish-backend
description: Use only for the fish TypeScript business backend, including authentication, video assets, analysis jobs, reports, model versions, admin APIs, and model-service integration.
---

# Fish TypeScript 后端（程鹏炜加载）

业务后端使用 TypeScript，建议 NestJS/Fastify。它负责身份、权限、视频资产、分析任务、报告和管理员接口；前端不能绕过后端访问模型服务或对象存储私有地址。

任务状态、attempt、回调幂等、上传校验、报告口径和模型版本必须与 `docs/design/technical-design.md` 一致。后端不加载 PyTorch 权重，不把训练代码复制到 TypeScript 工程。

如果未来增加自然语言报告解读或 Agent，单独创建 Java 21 + Spring Boot + Spring AI `agent-service`，通过版本化 HTTP/事件契约调用 TypeScript API；Agent 不是核心业务后端的替代品。
