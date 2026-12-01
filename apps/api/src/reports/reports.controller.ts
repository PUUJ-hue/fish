import { Controller, Get, Param } from "@nestjs/common";
import { CurrentUser } from "../auth/current-user.decorator.js";
import type { AuthenticatedUser } from "../auth/auth.types.js";
import { AnalysisJobsService } from "../analysis-jobs/analysis-jobs.service.js";
import { ReportsService } from "./reports.service.js";

@Controller("analysis-jobs")
export class ReportsController {
  constructor(
    private readonly reportsService: ReportsService,
    private readonly jobsService: AnalysisJobsService,
  ) {}

  /** 只有任务可见的人才能拿报告；权限统一走任务归属校验。 */
  @Get(":id/report")
  async get(@CurrentUser() user: AuthenticatedUser, @Param("id") id: string) {
    await this.jobsService.getForUser(id, user);
    return this.reportsService.getByJobId(id);
  }
}
