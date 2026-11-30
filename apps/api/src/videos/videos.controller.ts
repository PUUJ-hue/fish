import { Body, Controller, Headers, Post, UploadedFile, UseInterceptors } from "@nestjs/common";
import { FileInterceptor } from "@nestjs/platform-express";
import { VideosService } from "./videos.service.js";

@Controller("videos")
export class VideosController {
  constructor(private readonly videosService: VideosService) {}

  @Post()
  @UseInterceptors(FileInterceptor("file"))
  create(
    @Headers("x-user-id") userId: string | undefined,
    @UploadedFile() file: Express.Multer.File | undefined,
    @Body() body: { fileName?: string; sizeBytes?: string; durationMs?: string },
  ) {
    const ownerId = userId ?? "demo-user";
    return this.videosService.createMetadata(ownerId, {
      fileName: file?.originalname ?? body.fileName ?? "",
      sizeBytes: file?.size ?? Number(body.sizeBytes ?? 0),
      durationMs: body.durationMs ? Number(body.durationMs) : undefined,
    });
  }
}
