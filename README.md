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
