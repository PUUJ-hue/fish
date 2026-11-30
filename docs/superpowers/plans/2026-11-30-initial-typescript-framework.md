# Initial TypeScript Framework Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a runnable TypeScript monorepo foundation for the Fish project with a React web app, a NestJS business API, shared contracts, in-memory MVP auth/video/job flows, and local test/start commands.

**Architecture:** `apps/web` owns the React/Vite UI; `apps/api` owns auth, video metadata, analysis jobs and result placeholders; `packages/contracts` owns shared TypeScript types and validation. Python model inference remains an external service boundary and is not implemented in this foundation. An optional Java Spring AI agent is documented only, not added to the MVP.

**Tech Stack:** Node.js, npm workspaces, TypeScript, React, Vite, NestJS, Express multipart upload, JWT, Jest, Vitest, Zod.

**Spec:** `docs/requirements/product-requirements.md` and `docs/design/technical-design.md`

## Global Constraints

- Business application code uses TypeScript; Python remains the model training/GPU inference runtime.
- Frontend calls only the TypeScript API; it never calls the model service directly.
- MVP stores users, videos and analysis jobs in memory; persistence and object storage are explicit next steps.
- Analysis jobs expose status and result placeholders without pretending that a model has run.
- No credentials, videos, datasets or model weights enter Git.
- Every implementation task starts with a failing test and ends with the full relevant test suite passing.

## Review Focus

- Unauthorized access to another user's video/job is rejected by the API test suite.
- Duplicate registration and invalid login produce stable client errors.
- Multipart upload rejects unsupported media extensions and oversized files.
- Job creation preserves the requested model version/options and does not claim success before inference exists.
- Frontend handles loading, empty, failed and queued states without requiring the Python service.

### Task 1: Workspace and shared contracts

**Files:**
- Create: `package.json`, `tsconfig.base.json`, `tsconfig.json`, `.npmrc`
- Create: `packages/contracts/package.json`, `packages/contracts/tsconfig.json`, `packages/contracts/src/index.ts`
- Create: `apps/api/package.json`, `apps/web/package.json`
- Test: `packages/contracts/src/index.test.ts`

- [ ] Write failing contract tests for auth, video metadata and analysis job status schemas.
- [ ] Run the contract test and verify it fails because the package and schemas do not exist.
- [ ] Add npm workspaces, TypeScript configuration and shared Zod schemas/types.
- [ ] Run contract tests and workspace typecheck.

### Task 2: TypeScript API foundation

**Files:**
- Create: `apps/api/src/main.ts`, `apps/api/src/app.module.ts`
- Create: `apps/api/src/health/health.controller.ts`, `apps/api/src/health/health.module.ts`
- Create: `apps/api/src/auth/**`
- Create: `apps/api/src/common/**`
- Test: `apps/api/src/health/health.controller.spec.ts`, `apps/api/src/auth/auth.service.spec.ts`

- [ ] Write failing tests for `GET /api/v1/health`, registration, login and duplicate user rejection.
- [ ] Run API tests and verify they fail because the Nest modules/services do not exist.
- [ ] Implement NestJS bootstrap, validation, CORS, health endpoint, in-memory auth service and JWT login.
- [ ] Run API unit tests and API typecheck.

### Task 3: Video and analysis job MVP

**Files:**
- Create: `apps/api/src/videos/**`
- Create: `apps/api/src/analysis-jobs/**`
- Test: `apps/api/src/videos/videos.service.spec.ts`, `apps/api/src/analysis-jobs/analysis-jobs.service.spec.ts`

- [ ] Write failing service tests for video validation, ownership checks, job creation and job status retrieval.
- [ ] Run the focused tests and verify they fail before implementation.
- [ ] Implement in-memory video metadata storage, multipart upload boundary, job creation, status and result placeholder endpoints.
- [ ] Run the full API test suite and typecheck.

### Task 4: React web foundation

**Files:**
- Create: `apps/web/index.html`, `apps/web/vite.config.ts`, `apps/web/tsconfig.json`
- Create: `apps/web/src/main.tsx`, `apps/web/src/App.tsx`, `apps/web/src/api/client.ts`
- Create: `apps/web/src/pages/**`, `apps/web/src/styles.css`
- Test: `apps/web/src/App.test.tsx`

- [ ] Write a failing render test for the navigation and upload/task entry points.
- [ ] Run the frontend test and verify it fails because the app does not exist.
- [ ] Implement the React shell, login placeholder, upload form, task list and result placeholder using the shared contracts.
- [ ] Run frontend tests, typecheck and production build.

### Task 5: Local developer workflow and report

**Files:**
- Create: `docker-compose.yml` only if the local service boundary needs it; otherwise document the no-database MVP.
- Create: `docs/reports/2026-11-30-程鹏炜-前后端基础框架/工作报告.md`
- Modify: `README.md`, `docs/design/technical-design.md`

- [ ] Write a smoke-test checklist for API health, auth, upload metadata, job creation and web build.
- [ ] Run the workspace test/typecheck/build commands and record exact results.
- [ ] Document local start commands, current in-memory limitations and the Python model-service boundary.
- [ ] Commit the implementation and report on the feature branch.
