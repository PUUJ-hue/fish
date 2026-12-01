import { Body, Controller, Get, Param, Post, Query } from "@nestjs/common";
import { CurrentUser } from "../auth/current-user.decorator.js";
import type { AuthenticatedUser } from "../auth/auth.types.js";
import { AnalysisJobsService } from "./analysis-jobs.service.js";

@Controller("analysis-jobs")
export class AnalysisJobsController {
  constructor(private readonly jobsService: AnalysisJobsService) {}

  @Post()
  create(@CurrentUser() user: AuthenticatedUser, @Body() body: unknown) {
    return this.jobsService.create(user.id, body);
  }

  @Get()
  list(@CurrentUser() user: AuthenticatedUser, @Query() query: unknown) {
    return this.jobsService.listForUser(user, query);
  }

  @Get(":id")
  get(@CurrentUser() user: AuthenticatedUser, @Param("id") id: string) {
    return this.jobsService.getForUser(id, user);
  }

  @Get(":id/attempts")
  attempts(@CurrentUser() user: AuthenticatedUser, @Param("id") id: string) {
    return this.jobsService.listAttempts(id, user);
  }

  /** 用户只能取消自己的排队任务；运行中任务交给管理员。 */
  @Post(":id/cancel")
  cancel(@CurrentUser() user: AuthenticatedUser, @Param("id") id: string) {
    return this.jobsService.cancelByUser(id, user);
  }
}
