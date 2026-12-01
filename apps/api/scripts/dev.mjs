/**
 * 开发用启动器：
 * 1. contracts 和 api 各起一个 tsc --watch（contracts 的 exports 指向 dist，必须先编译）；
 * 2. node --watch 跑 dist/main.js，编译产物变化后自动重启。
 * 不用 tsx 是因为 esbuild 不支持 emitDecoratorMetadata，Nest 依赖注入会拿不到构造函数参数类型。
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { setTimeout as delay } from "node:timers/promises";

const npx = process.platform === "win32" ? "npx.cmd" : "npx";

const contracts = spawn(
  npx,
  ["tsc", "-p", "../../packages/contracts/tsconfig.json", "--watch", "--preserveWatchOutput"],
  { stdio: "inherit" },
);
const api = spawn(
  npx,
  ["tsc", "-p", "tsconfig.json", "--watch", "--preserveWatchOutput"],
  { stdio: "inherit" },
);

let server;
let stopping = false;

function startServer() {
  server = spawn(process.execPath, ["--watch", "dist/main.js"], { stdio: "inherit" });
  server.on("exit", (code) => {
    if (!stopping && code !== 0) {
      console.error(`[dev] API 进程退出，code=${code}`);
    }
  });
}

async function waitForBuild() {
  for (let attempt = 0; attempt < 240; attempt += 1) {
    if (existsSync("../../packages/contracts/dist/index.js") && existsSync("dist/main.js")) {
      startServer();
      return;
    }
    await delay(250);
  }
  console.error("[dev] 等待编译产物超时");
  process.exitCode = 1;
}

function shutdown(code = 0) {
  stopping = true;
  contracts.kill();
  api.kill();
  server?.kill();
  process.exit(code);
}

process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));

await waitForBuild();
