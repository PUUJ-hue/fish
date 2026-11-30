---
name: fish-frontend
description: Use only for the fish TypeScript frontend, including account pages, video upload, task progress, annotated-video playback, reports, and responsive acceptance checks.
---

# Fish TypeScript 前端（程鹏炜加载）

前端使用 React + Vite + TypeScript，只调用 TypeScript 业务 API，不直接访问 Python 模型服务、数据库或对象存储私有路径。

页面至少覆盖登录、注册、视频工作台、任务列表、结果播放、报告和管理员页面。结果页必须区分当前帧数量、轨迹数量、疑似死亡数量和像素/相对大小。

用户提供参考网站时，先按 `web-craft-skill` 的来源判定、基线、定点修改和运行时验收执行，不无授权复制第三方源码或素材。交付时检查桌面、平板、手机、键盘焦点、`prefers-reduced-motion` 和失败状态。
