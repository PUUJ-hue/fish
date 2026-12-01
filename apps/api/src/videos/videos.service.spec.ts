import { describe, expect, it } from "vitest";
import type { Repository } from "typeorm";
import { VideosService } from "./videos.service.js";
import { StorageService } from "./storage.service.js";
import type { VideoEntity } from "./video.entity.js";

function createVideoRepository() {
  const rows: VideoEntity[] = [];
  const repository = {
    create: (input: Partial<VideoEntity>) => ({
      createdAt: new Date(),
      updatedAt: new Date(),
      ...input,
    }),
    insert: async (input: VideoEntity) => {
      rows.push({ ...input });
    },
    findOne: async ({ where }: { where: Partial<VideoEntity> }) =>
      rows.find((row) =>
        Object.entries(where).every(([key, value]) => (row as never)[key] === value),
      ) ?? null,
    findAndCount: async () => [rows, rows.length] as [VideoEntity[], number],
    update: async (where: { id: string }, patch: Partial<VideoEntity>) => {
      const row = rows.find((candidate) => candidate.id === where.id);
      if (row) Object.assign(row, patch);
      return { affected: row ? 1 : 0 };
    },
    softDelete: async () => ({ affected: 1 }),
  };
  return { rows, repository: repository as unknown as Repository<VideoEntity> };
}

function createStorage() {
  return {
    resolveKey: (key: string) => key,
    buildVideoKey: (videoId: string, name: string) => `uploads/${videoId}${name.slice(name.lastIndexOf("."))}`,
    ensureDirFor: async () => undefined,
    sha256OfFile: async () => "a".repeat(64),
    exists: async () => true,
    fileSize: async () => 123,
  } as unknown as StorageService;
}

describe("VideosService", () => {
  it("rejects unsupported video extensions", async () => {
    const { repository } = createVideoRepository();
    const service = new VideosService(repository, createStorage());

    await expect(
      service.createMetadata("user-1", { fileName: "notes.txt", sizeBytes: 100 }),
    ).rejects.toMatchObject({ response: { code: "UNSUPPORTED_VIDEO" } });
  });

  it("stores metadata with the owner", async () => {
    const { repository } = createVideoRepository();
    const service = new VideosService(repository, createStorage());
    const video = await service.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 100 });

    expect(video.ownerId).toBe("user-1");
    expect(video.status).toBe("UPLOADED");
  });

  it("does not expose another user's video", async () => {
    const { repository } = createVideoRepository();
    const service = new VideosService(repository, createStorage());
    const video = await service.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 100 });

    await expect(
      service.getForUser(video.id, { id: "user-2", username: "bob", role: "USER" }),
    ).rejects.toMatchObject({ response: { code: "FORBIDDEN" } });
  });

  it("lets an admin read any video", async () => {
    const { repository } = createVideoRepository();
    const service = new VideosService(repository, createStorage());
    const video = await service.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 100 });

    const seen = await service.getForUser(video.id, {
      id: "admin-1",
      username: "admin",
      role: "ADMIN",
    });

    expect(seen.id).toBe(video.id);
  });

  it("rejects uploads above the configured size limit", async () => {
    const { repository } = createVideoRepository();
    const service = new VideosService(repository, createStorage());

    await expect(
      service.createMetadata("user-1", { fileName: "pond.mp4", sizeBytes: 900 * 1024 * 1024 }),
    ).rejects.toMatchObject({ response: { code: "VIDEO_TOO_LARGE" } });
  });
});
