import { describe, expect, it } from "vitest";
import { AuthService } from "./auth.service.js";

describe("AuthService", () => {
  it("registers and logs in a user", async () => {
    const service = new AuthService("test-secret");
    const registered = await service.register({ username: "alice", password: "password123" });
    const login = await service.login({ username: "alice", password: "password123" });

    expect(registered.user.username).toBe("alice");
    expect(login.accessToken).toEqual(expect.any(String));
  });

  it("rejects duplicate usernames", async () => {
    const service = new AuthService("test-secret");
    await service.register({ username: "alice", password: "password123" });

    await expect(service.register({ username: "alice", password: "password123" })).rejects.toThrow(
      "USERNAME_TAKEN",
    );
  });
});
