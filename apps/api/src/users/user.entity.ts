import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
  UpdateDateColumn,
} from "typeorm";
import type { UserRole, UserStatus } from "@fish/contracts";

@Entity("users")
export class UserEntity {
  @PrimaryColumn({ type: "char", length: 36 })
  id!: string;

  @Index("uq_users_username", { unique: true })
  @Column({ type: "varchar", length: 64 })
  username!: string;

  @Column({ name: "password_hash", type: "varchar", length: 100 })
  passwordHash!: string;

  @Column({ type: "enum", enum: ["USER", "ADMIN"], default: "USER" })
  role!: UserRole;

  @Column({ type: "enum", enum: ["ACTIVE", "DISABLED"], default: "ACTIVE" })
  status!: UserStatus;

  @CreateDateColumn({ name: "created_at", type: "datetime", precision: 3 })
  createdAt!: Date;

  @UpdateDateColumn({ name: "updated_at", type: "datetime", precision: 3 })
  updatedAt!: Date;
}
