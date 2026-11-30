import { Body, Controller, Post } from "@nestjs/common";
import { AuthService } from "./auth.service.js";

@Controller("auth")
export class AuthController {
  constructor(private readonly authService: AuthService) {}

  @Post("register")
  register(@Body() input: unknown) {
    return this.authService.register(input);
  }

  @Post("login")
  login(@Body() input: unknown) {
    return this.authService.login(input);
  }
}
