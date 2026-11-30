import { Injectable, UnauthorizedException } from "@nestjs/common";
import { JwtService } from "@nestjs/jwt";
import bcrypt from "bcryptjs";
import { randomUUID } from "node:crypto";
import { AuthLoginSchema, AuthRegisterSchema, type UserRole } from "@fish/contracts";

type StoredUser = {
  id: string;
  username: string;
  passwordHash: string;
  role: UserRole;
};

@Injectable()
export class AuthService {
  private readonly users = new Map<string, StoredUser>();
  private readonly jwt: JwtService;

  constructor(secret = process.env.JWT_SECRET ?? "dev-only-secret") {
    this.jwt = new JwtService({ secret });
  }

  async register(input: unknown) {
    const request = AuthRegisterSchema.parse(input);
    if (this.users.has(request.username)) {
      throw new Error("USERNAME_TAKEN");
    }

    const user: StoredUser = {
      id: randomUUID(),
      username: request.username,
      passwordHash: await bcrypt.hash(request.password, 10),
      role: "USER",
    };
    this.users.set(user.username, user);

    return { user: this.publicUser(user) };
  }

  async login(input: unknown) {
    const request = AuthLoginSchema.parse(input);
    const user = this.users.get(request.username);
    if (!user || !(await bcrypt.compare(request.password, user.passwordHash))) {
      throw new UnauthorizedException("INVALID_CREDENTIALS");
    }

    return {
      accessToken: await this.jwt.signAsync({ sub: user.id, role: user.role, username: user.username }),
      user: this.publicUser(user),
    };
  }

  getById(id: string) {
    const user = [...this.users.values()].find((candidate) => candidate.id === id);
    return user ? this.publicUser(user) : undefined;
  }

  private publicUser(user: StoredUser) {
    return { id: user.id, username: user.username, role: user.role };
  }
}
