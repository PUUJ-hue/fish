import { describe, expect, it } from "vitest";
import { HealthController } from "./health.controller.js";

describe("HealthController", () => {
  it("returns an API health payload", () => {
    expect(new HealthController().getHealth()).toMatchObject({
      status: "ok",
      service: "fish-api",
    });
  });
});
