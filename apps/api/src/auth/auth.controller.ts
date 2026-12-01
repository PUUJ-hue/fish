import { Body, Controller, Get, Patch, Post } from "@nestjs/common";
import { AuthLoginSchema, AuthRegisterSchema } from "@fish/contracts";
import { z } from "zod";
import { CurrentUser } from "./current-user.decorator.js";
import { Public } from "./public.decorator.js";
import { AuthService } from "./auth.service.js";
import type { AuthenticatedUser } from "./auth.types.js";
import { parseOrThrow } from "../common/api-error.js";

const ChangePasswordSchema = z.object({
  currentPassword: z.string().min(8).max(128),
  newPassword: z.string().min(8).max(128),
});

@Controller("auth")
export class AuthController {
  constructor(private readonly authService: AuthService) {}

  @Public()
  @Post("register")
  register(@Body() input: unknown) {
    parseOrThrow(AuthRegisterSchema, input);
    return this.authService.register(input);
  }

  @Public()
  @Post("login")
  login(@Body() input: unknown) {
    parseOrThrow(AuthLoginSchema, input);
    return this.authService.login(input);
  }

  @Get("me")
  me(@CurrentUser() user: AuthenticatedUser) {
    return { user };
  }

  @Patch("password")
  changePassword(@CurrentUser() user: AuthenticatedUser, @Body() input: unknown) {
    const request = parseOrThrow(ChangePasswordSchema, input);
    return this.authService.changePassword(user.id, request.currentPassword, request.newPassword);
  }
}
