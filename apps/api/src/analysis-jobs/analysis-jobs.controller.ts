import { Body, Controller, Get, Headers, Param, Post } from "@nestjs/common";
import { AnalysisJobCreateSchema } from "@fish/contracts";
import { AnalysisJobsService } from "./analysis-jobs.service.js";

@Controller("analysis-jobs")
export class AnalysisJobsController {
  constructor(private readonly jobsService: AnalysisJobsService) {}

  @Post()
  create(@Headers("x-user-id") userId: string | undefined, @Body() body: unknown) {
    return this.jobsService.create(userId ?? "demo-user", AnalysisJobCreateSchema.parse(body));
  }

  @Get(":id")
  get(@Headers("x-user-id") userId: string | undefined, @Param("id") id: string) {
    return this.jobsService.getForUser(id, userId ?? "demo-user");
  }
}
