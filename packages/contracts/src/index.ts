import { z } from "zod";

export const UserRoleSchema = z.enum(["USER", "ADMIN"]);
export type UserRole = z.infer<typeof UserRoleSchema>;

export const AuthRegisterSchema = z.object({
  username: z.string().trim().min(3).max(64),
  password: z.string().min(8).max(128),
});
export type AuthRegisterRequest = z.infer<typeof AuthRegisterSchema>;

export const AuthLoginSchema = AuthRegisterSchema;
export type AuthLoginRequest = z.infer<typeof AuthLoginSchema>;

export const VideoAssetStatusSchema = z.enum(["UPLOADED", "PROCESSING", "READY", "FAILED"]);
export type VideoAssetStatus = z.infer<typeof VideoAssetStatusSchema>;

export const VideoAssetSchema = z.object({
  id: z.string().min(1),
  ownerId: z.string().min(1),
  fileName: z.string().min(1),
  sizeBytes: z.number().int().nonnegative(),
  durationMs: z.number().int().nonnegative().optional(),
  status: VideoAssetStatusSchema,
  createdAt: z.string().datetime(),
});
export type VideoAsset = z.infer<typeof VideoAssetSchema>;

export const AnalysisJobStatusSchema = z.enum([
  "CREATED",
  "QUEUED",
  "RUNNING",
  "SUCCEEDED",
  "FAILED",
  "CANCELLED",
]);
export type AnalysisJobStatus = z.infer<typeof AnalysisJobStatusSchema>;

export const AnalysisJobSchema = z.object({
  id: z.string().min(1),
  ownerId: z.string().min(1),
  videoId: z.string().min(1),
  modelVersion: z.string().min(1),
  status: AnalysisJobStatusSchema,
  progress: z.number().min(0).max(100),
  createdAt: z.string().datetime(),
});
export type AnalysisJob = z.infer<typeof AnalysisJobSchema>;

export const ApiErrorSchema = z.object({
  code: z.string(),
  message: z.string(),
});

export const AnalysisJobCreateSchema = z.object({
  videoId: z.string().min(1),
  modelVersion: z.string().min(1).optional(),
});
export type AnalysisJobCreateRequest = z.infer<typeof AnalysisJobCreateSchema>;
