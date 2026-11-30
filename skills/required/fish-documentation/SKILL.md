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
5. 需求或接口变化必须同步更新对应设计和报告，并在 PR 中说明影响。

## 与模块 skill 的关系

所有成员加载本 skill；模型成员再加载 `fish-deep-learning`；程鹏炜处理前端、后端、测试或部署时才加载对应 owner-only skill。
