---
name: fish-frontend
description: Use when designing or implementing the fish TypeScript frontend, including account pages, video upload, task progress, annotated-video playback, reports, admin screens, or frontend acceptance checks.
---

# Fish TypeScript 前端

前端只调用 Spring Boot 业务 API，不直接访问 Python 模型服务、数据库或对象存储私有路径。页面必须能够区分任务状态、当前帧数量、轨迹数量和报告统计口径。

## 推荐技术边界

- React + Vite + TypeScript。
- 统一 API client；用 TanStack Query 管理服务端数据，用本地状态管理上传和播放器交互。
- 页面路由至少覆盖登录、注册、视频工作台、任务列表、结果报告和管理员页面。
- 类型优先从后端接口 schema 生成或手工维护，禁止在页面里重复猜字段名。

## 页面顺序

1. 先确定页面数据和状态：`QUEUED`、`RUNNING`、`SUCCEEDED`、`FAILED`、`CANCELLED`。
2. 再确定上传、进度、播放、报告的错误和空状态。
3. 最后处理视觉细节、动画和响应式。

## 视频结果页

- 默认显示标注视频，可切换原始视频。
- 明确标出时间、当前帧鱼数、类别、置信度、健康状态和死鱼颜色图例。
- 报告使用“平均当前帧数量”“轨迹数量”“疑似死亡数量”等完整文案，不把它们统称为真实鱼数。
- 没有相机标定时显示“像素/相对大小”，不显示厘米。
- 视频加载失败时保留报告和结构化结果入口，并给出可操作错误提示。

## 视觉参考与验收

用户给出参考网站时，先使用 `web-craft-skill` 的来源判定、基线、定点修改和运行时验收；没有参考网站时先建立自己的设计 token，再实现页面。不要无授权复制第三方源码或素材。

验收至少包含桌面 1440 宽、平板 768 宽、手机 390 宽；检查无横向溢出、键盘焦点可见、`prefers-reduced-motion` 可用、图片有 `alt`、播放器和报告在低带宽/失败状态下可理解。

## 交付证据

PR 必须包含页面路径、接口变更、验证命令、截图或录屏、移动端检查和已知限制。视觉改动应说明改动了哪些 token 或组件，不要夹带无关重构。

详细需求和接口以 [产品需求](../../docs/requirements/product-requirements.md) 与 [详细设计](../../docs/design/technical-design.md) 为准。
