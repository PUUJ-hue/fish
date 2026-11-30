---
name: fish-backend
description: Use when designing or implementing the fish Spring Boot backend, including authentication, video assets, analysis jobs, reports, model versions, admin APIs, or backend integration tests.
---

# Fish Spring Boot 后端

后端是唯一的业务入口。它负责用户权限、视频元信息、任务状态、报告查询和模型服务协调；前端不能绕过后端访问模型服务或对象存储私有地址。

## 模块边界

- `auth`：用户、角色、登录态和权限。
- `asset`：上传、元信息、对象存储键和下载授权。
- `analysis`：任务状态机、进度、重试、取消和参数快照。
- `model`：模型版本、启用状态和模型验收信息。
- `report`：结果文件和统计报告。
- `admin`：管理员查询和操作。
- `integration`：Python 模型服务客户端和回调。

## API 规则

1. 路径使用 `/api/v1`；模型内部接口使用 `/internal/v1`，不能混用权限边界。
2. 请求/响应字段与详细设计中的 JSON5 schema 一致，错误响应必须包含稳定错误码和用户可读消息。
3. 所有资源查询先校验当前用户是否拥有资源或管理员权限。
4. 上传文件必须后端重新校验 MIME、扩展名、大小、可读性和存储配额。
5. 任务状态只能按状态机迁移；旧回调不能覆盖新状态。
6. 重试生成新任务或新任务版本，不覆盖已完成结果。

## 模型服务集成

- 后端向 Python 服务发送 `jobId`、输入 URI、输出前缀、模型版本和参数快照。
- 回调使用 `jobId + statusVersion` 或等价幂等键。
- 超时、断连、重复回调和模型服务不可用都要转成可查询的任务状态。
- 日志记录任务编号、模型版本和错误类别，不记录 Token、密码或完整签名 URL。

## 数据设计

首版核心表：`user_account`、`video_asset`、`analysis_job`、`analysis_result`、`model_version`、`inference_callback_log`。报告必须保存模型版本、参数摘要、单位和统计口径；没有标定时不能把像素值写成厘米。

## 测试重点

- 普通用户不能读取他人资源，管理员能力不能靠前端隐藏保证。
- 上传失败不会创建可运行任务。
- 重复提交和重复回调不会产生重复结果。
- 失败任务可重试，成功任务历史不被覆盖。
- 从上传到报告的集成测试使用固定样例视频或模型服务 stub。

接口和数据以 [详细设计](../../docs/design/technical-design.md) 为准；实现前先更新 schema 和状态定义。
