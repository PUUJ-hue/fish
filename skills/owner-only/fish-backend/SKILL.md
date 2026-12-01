---
name: fish-backend
description: Use only for the fish TypeScript business backend, including authentication, video assets, analysis jobs, reports, model versions, admin APIs, and model-service integration.
---

# Fish TypeScript 后端（程鹏炜加载）

业务后端使用 TypeScript（NestJS 11 + TypeORM 1 + MySQL 8）。它负责身份、权限、视频资产、分析任务、报告和管理员接口；前端不能绕过后端访问模型服务或对象存储私有地址。

任务状态、attempt、回调幂等、上传校验、报告口径和模型版本必须与 `docs/design/technical-design.md` 一致，worker 协议见 `docs/design/model-service-protocol.md`。后端不加载 PyTorch 权重，不把训练代码复制到 TypeScript 工程。

## 必须遵守

1. **鉴权**：全局 JWT Guard 默认保护所有路由，新增公开路由必须显式 `@Public()`；管理员路由加 `@Roles("ADMIN")`。禁止再引入 `x-user-id` 之类的开发用身份头。
2. **越权返回 403，未登录 401**：普通用户只能访问自己的视频、任务和报告；管理员可跨用户查询。
3. **错误体统一 `{ code, message }`**：用 `common/api-error.ts` 的 helper 抛出，不要直接抛裸 `Error`。
4. **状态机**：任务流转只能走 `analysis-jobs` 服务里的流转表；非法流转返回 409 `INVALID_JOB_STATE`。
5. **上传**：扩展名/大小白名单来自环境变量，落盘到 `STORAGE_DIR/uploads/`；数据库只存相对 `storageKey`。
6. **迁移**：表结构改动写新迁移文件，不在生产用 `synchronize`；实体只声明 `@Column` 类型，json 列用宽松记录类型避开 TypeORM 的 DeepPartial 限制。
7. **测试**：服务层单测用假 Repository，不依赖真实 MySQL；改状态机、权限、报告幂等必须补测试。

## 本地环境

- `.env` 从 `.env.example` 复制，禁止提交；`DB_*` 指向本地 MySQL，`WORKER_TOKEN` 与 Python worker 一致。
- `pnpm --filter @fish/api db:migrate` / `db:seed` 初始化；`pnpm dev` 用 `tsc --watch` + `node --watch`（不要改回 tsx，esbuild 不支持装饰器元数据）。
- 健康检查 `GET /api/v1/health` 会返回数据库状态和队列数量，可作为冒烟第一站。

如果未来增加自然语言报告解读或 Agent，单独创建 Java 21 + Spring Boot + Spring AI `agent-service`，通过版本化 HTTP/事件契约调用 TypeScript API；Agent 不是核心业务后端的替代品。
