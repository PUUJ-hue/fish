# Fish Farm Video Intelligence

养殖鱼类视频识别与分析系统。当前阶段以“用户上传养殖场视频，后台异步分析，播放带标注的视频并查看汇总报告”为交付目标；硬件摄像头实时接入作为后续适配能力。

## 文档入口

- [产品需求文档](docs/requirements/product-requirements.md)
- [详细设计文档](docs/design/technical-design.md)
- [团队协作与仓库规范](docs/team/project-governance.md)
- [模型实验记录模板](docs/model/experiment-record-template.md)
- [死鱼数据集选择与维护规范](docs/datasets/dead-fish-dataset-selection.md)
- [工作报告归档](docs/reports/README.md)
- [共享 skills 目录](skills/README.md)

## 当前范围

- 前端：TypeScript Web 应用，负责账号、视频上传、任务进度、标注视频播放和报告展示。
- 后端：Spring Boot 业务服务，负责身份、权限、视频资产、分析任务和报告查询。
- 模型：独立 Python 推理服务，负责检测/分割、跟踪、健康状态判定和带标注视频生成。
- 训练：AutoDL + Conda + Python 3.10，三位模型成员按照实验记录规范维护数据集、参数和模型版本。

本仓库第一阶段只维护需求、设计、协作规范和 skills，不包含业务实现代码。

## 新成员使用方式

本仓库不使用新的外部文档平台；需求、设计、实验和工作报告都以 Markdown 形式提交到 GitHub。

### 1. 获取仓库

有仓库写权限的成员：

```powershell
git clone https://github.com/cheng180/fish.git
cd fish
```

没有写权限的成员先 Fork `cheng180/fish`，再 clone 自己的 fork：

```powershell
git clone https://github.com/<your-account>/fish.git
cd fish
git remote add upstream https://github.com/cheng180/fish.git
```

无论是 clone 官方仓库还是 fork，都不能直接向 `main` 推送。

### 2. 加载对应 skill

先加载 `fish-project-governance`，再按工作内容加载一个或多个模块 skill：

| 工作内容 | 加载 skill | 主要文档 |
|---|---|---|
| 需求、Issue、分支、PR、报告 | `fish-project-governance` | `docs/team/project-governance.md`、`docs/reports/README.md` |
| TypeScript 页面、上传、播放器、报告展示 | `fish-frontend` | `docs/requirements/product-requirements.md`、`docs/design/technical-design.md` |
| Spring Boot API、权限、任务、报告 | `fish-backend` | `docs/design/technical-design.md` |
| Python 推理、检测/分割、跟踪、叠加视频 | `fish-video-analysis` | `docs/design/technical-design.md` |
| AutoDL、数据集、训练、增强、模型评估 | `fish-model-training` + `fish-dataset-curation` | `docs/datasets/`、`docs/model/` |
| 联调、固定样例、部署、回滚 | `fish-release-testing` | `docs/requirements/product-requirements.md`、`docs/team/project-governance.md` |

如果宿主不会自动发现仓库内的 skill，可将对应目录复制到本机 Agent Skills 根目录。Windows PowerShell 示例：

```powershell
$skillRoot = Join-Path $env:USERPROFILE '.codex\skills'
New-Item -ItemType Directory -Force $skillRoot | Out-Null
Copy-Item .\skills\fish-project-governance $skillRoot -Recurse -Force
Copy-Item .\skills\fish-backend $skillRoot -Recurse -Force
```

只复制当前工作需要的 skill；skill 更新后重新从仓库同步，不在本机私自维护另一份规则。

### 3. 标准工作流程

1. 先创建 Issue：写清背景、目标/非目标、影响模块、验收条件、依赖和风险。
2. 从最新 `main` 创建个人分支，例如 `feat/123-video-upload`、`model/124-dead-fish-baseline`、`docs/125-dataset-report`。
3. 按工作起始日期、姓名和工作内容创建报告目录：

   ```text
   docs/reports/YYYY-MM-DD-姓名-工作内容/工作报告.md
   ```

4. 加载对应 skill，按需求/设计文档中的接口和验收标准工作。
5. 本地验证并把命令、结果、截图/视频、模型版本或数据集版本写入报告和 PR。
6. 推送个人分支，创建 PR，关联 Issue，邀请对应模块成员 Review。
7. 修复 Review 意见；由仓库维护者合并到 `main`，验证完成后再关闭 Issue。

### 4. 不允许的操作

- 直接推送或直接修改 `main`。
- 把密码、Token、SSH 私钥、用户视频、数据集压缩包或模型权重提交到仓库。
- 用“效果更好”“已经完成”等没有命令和数据支撑的描述替代验证证据。
- 用新的外部文档平台替代本仓库的需求、设计、实验和工作报告。
