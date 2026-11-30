import { ForbiddenException, Injectable, NotFoundException } from "@nestjs/common";
import { randomUUID } from "node:crypto";
import { AnalysisJobSchema, type AnalysisJob, type AnalysisJobCreateRequest } from "@fish/contracts";
import { VideosService } from "../videos/videos.service.js";

@Injectable()
export class AnalysisJobsService {
  private readonly jobs = new Map<string, AnalysisJob>();

  constructor(private readonly videosService: VideosService) {}

  create(ownerId: string, input: AnalysisJobCreateRequest) {
    const video = this.videosService.getForUser(input.videoId, ownerId);
    const job = AnalysisJobSchema.parse({
      id: `job_${randomUUID()}`,
      ownerId,
      videoId: video.id,
      modelVersion: input.modelVersion ?? "default",
      status: "QUEUED",
      progress: 0,
      createdAt: new Date().toISOString(),
    });
    this.jobs.set(job.id, job);
    return job;
  }

  getForUser(id: string, ownerId: string) {
    const job = this.jobs.get(id);
    if (!job) throw new NotFoundException("JOB_NOT_FOUND");
    if (job.ownerId !== ownerId) throw new ForbiddenException("FORBIDDEN");
    return job;
  }
}
