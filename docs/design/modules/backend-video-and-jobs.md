# 视频资产与分析任务模块详细设计

对应需求：FR-02（视频上传）、FR-03（分析任务）。

## 1. 目标和边界

负责视频文件接收、落盘、元信息、软删除，以及分析任务的创建、状态机、attempt（每次领取）、取消与重试。

- **负责**：上传校验、存储键与哈希、原始视频下载（Range）、任务状态机、参数快照、attempt 记录、租约语义、非法流转拦截。
- **不负责**：视频解码、抽帧、推理、结果视频渲染（[模型服务任务协议](../model-service-protocol.md)）；报告内容生成（[报告与管理台模块](./backend-reports-and-admin.md)）。

## 2. 数据

`videos`：

| 列 | 说明 |
|---|---|
| `storage_key` | **相对**路径，如 `uploads/2026/12/<videoId>.mp4`；绝不入库绝对路径 |
| `size_bytes` / `sha256` | 落盘后计算，用于完整性校验 |
| `status` | `UPLOADED`/`PROBING`/`PROBED`/`PROCESSING`/`READY`/`FAILED` |
| `duration_ms` / `width` / `height` / `frame_rate` / `frame_count` / `codec` / `probed_at` | **由 worker 用 FFprobe 回填**，后端不猜 |
| `deleted_at` | 软删除 |

`analysis_jobs`：`owner_id`、`video_id`、`model_version`、`status`、`progress`、`progress_stage`、`processed_frames`、`total_frames`、`parameters`（参数快照）、`attempt_count`、`current_attempt_id`、`lease_expires_at`、`started_at`、`finished_at`、`failure_code`、`failure_message`、`retry_of_job_id`。

`job_attempts`：`job_id` + `attempt_no`（唯一）、`status`、`worker_id`、`claimed_at`、`heartbeat_at`、`lease_expires_at`、`finished_at`、`error_code`、`error_message`。

## 3. 上传流程

1. 校验扩展名（`.mp4/.mov/.avi/.mkv`）和大小（1 字节 ~ `MAX_UPLOAD_MB`），超限 400 `VIDEO_TOO_LARGE`。
2. multer 先写 `STORAGE_DIR/tmp`，服务层移动到 `uploads/YYYY/MM/<videoId>.<ext>`，计算 sha256。
3. 入库 `status=UPLOADED`；返回 `VideoAsset`。
4. 原始视频与结果产物（`results/<jobId>/<attemptId>/`）分目录，**重试不会覆盖原始视频**。

下载 `GET /videos/:id/file` 带权限校验和 Range 支持（浏览器拖动进度）；非所有者 403，管理员可访问全部。

## 4. 任务状态机

```text
CREATED ──> QUEUED ──claim──> RUNNING ──result(SUCCEEDED)──> SUCCEEDED
    │           │                 │
    │           │                 ├──result(FAILED)──> FAILED ──admin retry──> 新任务 QUEUED
    │           └──cancel──> CANCELLED                 └──租约过期──> FAILED(LEASE_EXPIRED)
    └──cancel──> CANCELLED
```

- 流转表集中在 `analysis-jobs.service.ts` 的 `ALLOWED_TRANSITIONS`，非法流转 409 `INVALID_JOB_STATE`。
- 创建任务即 `QUEUED`，同时保存参数快照（`sampleFps`/`overlay`/`confidenceThreshold`/`extra`）。
- 取消规则：普通用户只能取消自己的 `CREATED`/`QUEUED`；`RUNNING` 只能由管理员取消（避免和 worker 争锁）。
- 重试规则：只有 `FAILED`/`CANCELLED` 可重试；**创建新任务编号**并写 `retry_of_job_id`，不覆盖历史 attempt 和报告。

## 5. 接口

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| POST | `/api/v1/videos` | 登录 | multipart 上传，或元信息登记（联调） |
| GET | `/api/v1/videos` | 登录 | 分页 + `status` 过滤；普通用户只看自己的 |
| GET | `/api/v1/videos/:id` | 登录 | 详情（含 worker 回填的元信息） |
| GET | `/api/v1/videos/:id/file` | 登录 | 原始视频，支持 Range |
| DELETE | `/api/v1/videos/:id` | 登录 | 软删除 |
| POST | `/api/v1/analysis-jobs` | 登录 | 创建任务（`videoId` + 可选 `modelVersion`/`parameters`） |
| GET | `/api/v1/analysis-jobs` | 登录 | 分页 + `status`/`videoId` 过滤 |
| GET | `/api/v1/analysis-jobs/:id` | 登录 | 详情（状态、进度、attempt 数、失败原因） |
| GET | `/api/v1/analysis-jobs/:id/attempts` | 登录 | attempt 列表 |
| POST | `/api/v1/analysis-jobs/:id/cancel` | 登录 | 用户取消排队任务 |
| GET | `/api/v1/analysis-jobs/:id/result-video` | 登录 | 带标注结果视频（Range），未产出返回 404 |

## 6. 验收口径

- 上传：非法扩展名 400 `UNSUPPORTED_VIDEO`；超限 400 `VIDEO_TOO_LARGE`；落盘文件大小与入库一致，sha256 可复算。
- 权限：跨用户访问视频/任务 403；管理员可访问。
- 状态机：`SUCCEEDED -> RUNNING` 400/409 被拒；重试生成新任务且 `retryOfJobId` 指向原任务。
- 单测覆盖：扩展名、大小、跨用户 403、管理员跨用户可读、创建任务快照、取消限制、重试、状态流转、进度更新。

## 7. 风险与后续

- **无分片上传/断点续传**：大文件中断要重传；后续可改 presigned 直传对象存储。
- **无病毒扫描和真实文件类型嗅探**：目前靠扩展名 + MIME 白名单，生产需加魔数校验。
- **软删除不联动派生结果**：删除视频后任务和报告仍保留（FR-04.1 要求受保留策略约束），下一步补级联策略。
- **本地磁盘存储**：多机部署前必须换对象存储适配器，`storage_key` 设计已为此预留。
- **进度是轮询读取**：任务量大时可考虑 SSE/WebSocket 推送。
