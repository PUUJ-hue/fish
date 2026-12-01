import {
  Body,
  Controller,
  Delete,
  Get,
  Headers,
  Param,
  Post,
  Query,
  Res,
  StreamableFile,
  UploadedFile,
  UseInterceptors,
} from "@nestjs/common";
import { FileInterceptor } from "@nestjs/platform-express";
import type { Response } from "express";
import { createReadStream } from "node:fs";
import { z } from "zod";
import { CurrentUser } from "../auth/current-user.decorator.js";
import type { AuthenticatedUser } from "../auth/auth.types.js";
import { badRequest, parseOrThrow } from "../common/api-error.js";
import { StorageService } from "./storage.service.js";
import { VideosService } from "./videos.service.js";

const MetadataOnlyUploadSchema = z.object({
  fileName: z.string().min(1),
  sizeBytes: z.coerce.number().int().positive(),
  durationMs: z.coerce.number().int().nonnegative().optional(),
});

/** multer 默认按 latin1 解释文件名，中文名需要转回 UTF-8。 */
function decodeOriginalName(name: string): string {
  if (!/[\u0080-\u00ff]/.test(name)) return name;
  return Buffer.from(name, "latin1").toString("utf8");
}

@Controller("videos")
export class VideosController {
  constructor(
    private readonly videosService: VideosService,
    private readonly storage: StorageService,
  ) {}

  @Post()
  @UseInterceptors(FileInterceptor("file"))
  async create(
    @CurrentUser() user: AuthenticatedUser,
    @UploadedFile() file: Express.Multer.File | undefined,
    @Body() body: unknown,
  ) {
    if (file) {
      return this.videosService.createFromUpload(user.id, {
        originalName: decodeOriginalName(file.originalname),
        mimeType: file.mimetype,
        sizeBytes: file.size,
        absolutePath: file.path,
      });
    }
    const input = parseOrThrow(MetadataOnlyUploadSchema, body);
    return this.videosService.createMetadata(user.id, input);
  }

  @Get()
  list(@CurrentUser() user: AuthenticatedUser, @Query() query: unknown) {
    return this.videosService.listForUser(user, query);
  }

  @Get(":id")
  get(@CurrentUser() user: AuthenticatedUser, @Param("id") id: string) {
    return this.videosService.getForUser(id, user);
  }

  /** 原始视频下载：带权限校验，支持 Range 以便浏览器播放器拖动进度。 */
  @Get(":id/file")
  async download(
    @CurrentUser() user: AuthenticatedUser,
    @Param("id") id: string,
    @Headers("range") range: string | undefined,
    @Res({ passthrough: true }) response: Response,
  ) {
    const video = await this.videosService.getEntityForUser(id, user);
    const absolutePath = await this.videosService.absolutePathOf(video);
    const size = await this.storage.fileSize(absolutePath);

    response.setHeader("Content-Type", video.mimeType ?? "video/mp4");
    response.setHeader("Accept-Ranges", "bytes");

    if (range) {
      const match = /bytes=(\d*)-(\d*)/.exec(range);
      const start = match && match[1] ? Number(match[1]) : 0;
      const end = match && match[2] ? Number(match[2]) : size - 1;
      if (Number.isNaN(start) || Number.isNaN(end) || start > end || start >= size) {
        throw badRequest("RANGE_INVALID", "非法的 Range 请求");
      }
      response.status(206);
      response.setHeader("Content-Range", `bytes ${start}-${end}/${size}`);
      response.setHeader("Content-Length", String(end - start + 1));
      return new StreamableFile(createReadStream(absolutePath, { start, end }));
    }

    response.setHeader("Content-Length", String(size));
    return new StreamableFile(createReadStream(absolutePath));
  }

  @Delete(":id")
  remove(@CurrentUser() user: AuthenticatedUser, @Param("id") id: string) {
    return this.videosService.softDelete(id, user);
  }
}
