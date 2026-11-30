---
name: fish-documentation
description: Use when writing or updating fish requirements, technical design, API contracts, model experiment records, dataset reports, work reports, or PR evidence.
---

# Fish 文档规范（所有成员必加载）

所有项目文档、实验记录和工作报告只提交到 `fish` GitHub 仓库，不新建外部文档副本。

## 选择文档位置

- 需求：`docs/requirements/`
- 详细设计和接口：`docs/design/`
- 数据集清单与选择：`docs/datasets/`
- 模型实验：`docs/model/`
- 每次工作报告：`docs/reports/YYYY-MM-DD-姓名-工作内容/工作报告.md`

## 写作要求

1. 先写目标、范围、不做项、负责人、依赖和验收标准。
2. 接口字段、时间单位、坐标系、类别字典和模型版本写成可复制的契约。
3. 用“谁在什么条件下做什么”描述流程；不要用无法验证的“效果好”“基本完成”。
4. 记录来源、版本、命令、验证证据和限制；历史报告不覆盖。
5. 工作报告的验证证据必须包含截图文件：PNG 优先，和 `工作报告.md` 放在同级目录，并在报告中用 Markdown 图片或文件名引用。
6. 截图可以来自本地页面、终端、接口响应、测试报告、训练曲线或结果视频关键帧；如果维护者没有截图工具，应让 Agent 协助截图后再人工检查。
7. 需求或接口变化必须同步更新对应设计和报告，并在 PR 中说明影响。

## 截图证据规则

推荐目录结构：

```text
docs/reports/YYYY-MM-DD-姓名-工作内容/
├─ 工作报告.md
├─ evidence-01-页面或命令.png
└─ evidence-02-结果或日志.png
```

截图必须能够对应报告中的一个验收条件或验证命令。截图前先检查并裁剪敏感信息；原始视频、权重和大文件不因截图规则而提交。

## 与模块 skill 的关系

所有成员加载本 skill；模型成员再加载 `fish-deep-learning`；程鹏炜处理前端、后端、测试或部署时才加载对应 owner-only skill。
