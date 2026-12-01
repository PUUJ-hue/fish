import type { AnalysisJob, AnalysisJobParameters } from "@fish/contracts";
import type { AnalysisJobEntity } from "./analysis-job.entity.js";

export function toAnalysisJob(entity: AnalysisJobEntity): AnalysisJob {
  return {
    id: entity.id,
    ownerId: entity.ownerId,
    videoId: entity.videoId,
    modelVersion: entity.modelVersion,
    status: entity.status,
    progress: entity.progress,
    createdAt: entity.createdAt.toISOString(),
    updatedAt: entity.updatedAt.toISOString(),
    attemptCount: entity.attemptCount,
    ...(entity.parameters ? { parameters: entity.parameters as AnalysisJobParameters } : {}),
    ...(entity.progressStage
      ? {
          progressDetail: {
            stage: entity.progressStage,
            percent: entity.progress,
            updatedAt: entity.updatedAt.toISOString(),
            ...(entity.processedFrames !== null ? { processedFrames: entity.processedFrames } : {}),
            ...(entity.totalFrames !== null ? { totalFrames: entity.totalFrames } : {}),
          },
        }
      : {}),
    ...(entity.currentAttemptId ? { currentAttemptId: entity.currentAttemptId } : {}),
    ...(entity.startedAt ? { startedAt: entity.startedAt.toISOString() } : {}),
    ...(entity.finishedAt ? { finishedAt: entity.finishedAt.toISOString() } : {}),
    ...(entity.failureCode ? { failureCode: entity.failureCode } : {}),
    ...(entity.failureMessage ? { failureMessage: entity.failureMessage } : {}),
    ...(entity.retryOfJobId ? { retryOfJobId: entity.retryOfJobId } : {}),
  };
}
