import { describe, expect, it } from "vitest";
import { AnalysisJobsService } from "./analysis-jobs.service.js";
import { VideosService } from "../videos/videos.service.js";

describe("AnalysisJobsService", () => {
  it("creates a queued job for the video owner", () => {
    const videos = new VideosService();
    const video = videos.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 100 });
    const jobs = new AnalysisJobsService(videos);

    const job = jobs.create("user-1", { videoId: video.id, modelVersion: "baseline" });

    expect(job.status).toBe("QUEUED");
    expect(job.modelVersion).toBe("baseline");
  });

  it("does not expose another user's job", () => {
    const videos = new VideosService();
    const video = videos.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 100 });
    const jobs = new AnalysisJobsService(videos);
    const job = jobs.create("user-1", { videoId: video.id });

    expect(() => jobs.getForUser(job.id, "user-2")).toThrow("FORBIDDEN");
  });
});
