import { Module } from "@nestjs/common";
import { AnalysisJobsModule } from "./analysis-jobs/analysis-jobs.module.js";
import { AuthModule } from "./auth/auth.module.js";
import { HealthModule } from "./health/health.module.js";
import { VideosModule } from "./videos/videos.module.js";

@Module({ imports: [HealthModule, AuthModule, VideosModule, AnalysisJobsModule] })
export class AppModule {}
