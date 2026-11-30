import { BadRequestException, ForbiddenException, Injectable, NotFoundException } from "@nestjs/common";
import { randomUUID } from "node:crypto";
import { VideoAssetSchema, type VideoAsset } from "@fish/contracts";

const SUPPORTED_EXTENSIONS = new Set([".mp4", ".mov", ".avi", ".mkv"]);

@Injectable()
export class VideosService {
  private readonly videos = new Map<string, VideoAsset>();

  createMetadata(ownerId: string, input: { fileName: string; sizeBytes: number; durationMs?: number }) {
    const extension = input.fileName.slice(input.fileName.lastIndexOf(".")).toLowerCase();
    if (!SUPPORTED_EXTENSIONS.has(extension)) {
      throw new BadRequestException("UNSUPPORTED_VIDEO");
    }
    if (input.sizeBytes <= 0 || input.sizeBytes > 500 * 1024 * 1024) {
      throw new BadRequestException("VIDEO_SIZE_INVALID");
    }

    const video = VideoAssetSchema.parse({
      id: `video_${randomUUID()}`,
      ownerId,
      fileName: input.fileName,
      sizeBytes: input.sizeBytes,
      durationMs: input.durationMs,
      status: "UPLOADED",
      createdAt: new Date().toISOString(),
    });
    this.videos.set(video.id, video);
    return video;
  }

  getForUser(id: string, ownerId: string) {
    const video = this.videos.get(id);
    if (!video) throw new NotFoundException("VIDEO_NOT_FOUND");
    if (video.ownerId !== ownerId) throw new ForbiddenException("FORBIDDEN");
    return video;
  }
}
