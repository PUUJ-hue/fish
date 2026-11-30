import { describe, expect, it } from "vitest";
import { VideosService } from "./videos.service.js";

describe("VideosService", () => {
  it("rejects unsupported video extensions", () => {
    const service = new VideosService();

    expect(() => service.createMetadata("user-1", { fileName: "notes.txt", sizeBytes: 100 })).toThrow(
      "UNSUPPORTED_VIDEO",
    );
  });

  it("stores metadata with the owner", () => {
    const service = new VideosService();
    const video = service.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 100 });

    expect(video.ownerId).toBe("user-1");
    expect(video.status).toBe("UPLOADED");
  });
});
