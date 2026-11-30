import { Module } from "@nestjs/common";
import { VideosModule } from "../videos/videos.module.js";
import { AnalysisJobsController } from "./analysis-jobs.controller.js";
import { AnalysisJobsService } from "./analysis-jobs.service.js";

@Module({
  imports: [VideosModule],
  controllers: [AnalysisJobsController],
  providers: [AnalysisJobsService],
})
export class AnalysisJobsModule {}
