import { describe, expect, it } from "vitest";
import { AnalysisJobStatusSchema, AuthRegisterSchema, VideoAssetSchema } from "./index.js";

describe("shared contracts", () => {
  it("accepts a valid registration request", () => {
    expect(AuthRegisterSchema.parse({ username: "alice", password: "password123" })).toEqual({
      username: "alice",
      password: "password123",
    });
  });

  it("rejects a video asset without an owner", () => {
    expect(() => VideoAssetSchema.parse({ id: "v1", fileName: "pond.mp4" })).toThrow();
  });

  it("keeps analysis job states explicit", () => {
    expect(AnalysisJobStatusSchema.parse("QUEUED")).toBe("QUEUED");
    expect(() => AnalysisJobStatusSchema.parse("DONE")).toThrow();
  });
});
