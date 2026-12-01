import { Injectable } from "@nestjs/common";
import { JwtService } from "@nestjs/jwt";
import bcrypt from "bcryptjs";
import { randomUUID } from "node:crypto";
import { AuthLoginSchema, AuthRegisterSchema, type PublicUser } from "@fish/contracts";
import { Repository } from "typeorm";
import { InjectRepository } from "@nestjs/typeorm";
import { conflict, parseOrThrow, unauthorized } from "../common/api-error.js";
import { loadEnv } from "../config/env.js";
import { UserEntity } from "../users/user.entity.js";
import type { AuthenticatedUser, JwtPayload } from "./auth.types.js";

@Injectable()
export class AuthService {
  private readonly jwt: JwtService;
  private readonly expiresInSeconds: number;

  constructor(
    @InjectRepository(UserEntity) private readonly users: Repository<UserEntity>,
    jwt?: JwtService,
  ) {
    const env = loadEnv();
    this.jwt = jwt ?? new JwtService({ secret: env.jwtSecret });
    this.expiresInSeconds = env.jwtExpiresInSeconds;
  }

  async register(input: unknown) {
    const request = parseOrThrow(AuthRegisterSchema, input);
    const existing = await this.users.findOne({ where: { username: request.username } });
    if (existing) {
      throw conflict("USERNAME_TAKEN", "该用户名已被注册");
    }

    const user = this.users.create({
      id: randomUUID(),
      username: request.username,
      passwordHash: await bcrypt.hash(request.password, 10),
      role: "USER",
      status: "ACTIVE",
    });
    await this.users.insert(user);

    return { user: toPublicUser(user) };
  }

  async login(input: unknown) {
    const request = parseOrThrow(AuthLoginSchema, input);
    const user = await this.users.findOne({ where: { username: request.username } });
    if (!user || !(await bcrypt.compare(request.password, user.passwordHash))) {
      throw unauthorized("用户名或密码错误");
    }
    if (user.status === "DISABLED") {
      throw unauthorized("账号已被禁用，请联系管理员");
    }

    const payload: JwtPayload = { sub: user.id, username: user.username, role: user.role };
    return {
      accessToken: await this.jwt.signAsync(payload, { expiresIn: this.expiresInSeconds }),
      expiresIn: this.expiresInSeconds,
      user: toPublicUser(user),
    };
  }

  /** JWT guard 每次请求都回查数据库，禁用账号立即失效。 */
  async findActiveUser(id: string): Promise<AuthenticatedUser | undefined> {
    const user = await this.users.findOne({ where: { id } });
    if (!user || user.status !== "ACTIVE") return undefined;
    return { id: user.id, username: user.username, role: user.role };
  }

  async findById(id: string) {
    return this.users.findOne({ where: { id } });
  }

  /** 修改密码：用于管理员首次登录后改掉默认密码。 */
  async changePassword(userId: string, currentPassword: string, newPassword: string) {
    const user = await this.users.findOne({ where: { id: userId } });
    if (!user) throw unauthorized();
    if (!(await bcrypt.compare(currentPassword, user.passwordHash))) {
      throw unauthorized("当前密码不正确");
    }
    await this.users.update({ id: userId }, { passwordHash: await bcrypt.hash(newPassword, 10) });
    return { ok: true };
  }
}

export function toPublicUser(user: Pick<UserEntity, "id" | "username" | "role">): PublicUser {
  return { id: user.id, username: user.username, role: user.role };
}
