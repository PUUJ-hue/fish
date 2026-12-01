# 模型训练/图像识别总模块详细设计

## 1. 模块定位与架构

本模块负责从养殖鱼类图像或视频帧中得到可供后端和视频渲染使用的检测、分割、健康状态和尺寸基础结果。训练工程统一位于 `training/`，模型训练和 GPU 推理使用 Python/PyTorch；业务 API 不复制训练代码。

**设计思想：隔离 + 接口化。** 一个功能模块 = 一个主文件夹 = 一套接口；模块之间不互相 import，跨模块调度由独立控制程序完成。

```text
training/
├─ modules/                   # 功能模块：一个模块一个主文件夹
│  ├─ classification/         # cls 二分类（主责：姜瀚镇）
│  │  ├─ api.py               #   模块接口
│  │  ├─ fish_train/          #   YOLO26 框架：config / labels / engine / datasets / seed / envinfo
│  │  ├─ configs/             #   exp-001 基线 + cls-NNN
│  │  └─ tools/               #   数据准备（RAS-MortDB 转换、smoke、下载）
│  ├─ segmentation/           # seg 分割（主责：刘浩洋），复用 classification/fish_train
│  │  ├─ api.py
│  │  ├─ configs/             #   exp-002 基线 + seg-NNN
│  │  └─ src/                 #   分割专属：掩码质量、后处理
│  └─ underwater/             # underwater 水下数据（主责：潘宇恒，只有接口声明）
│     ├─ api.py
│     ├─ configs/
│     └─ src/
├─ control/run.py             # 控制程序：唯一跨模块调度入口
└─ tests/                     # 框架回归测试 + 跨模块接口契约自检
```

## 2. 三个功能模块

| 代号 | 模块 | 主文件夹 | 主责 | 负责内容 | 详细设计 |
|---|---|---|---|---|---|
| `cls` | 活鱼死鱼二分类 | `modules/classification/` | 姜瀚镇 | `task: detect` 配置、类别级指标、死鱼误报漏报、场景分层 | [live-dead-classification.md](./live-dead-classification.md) |
| `seg` | 活鱼实例分割 | `modules/segmentation/` | 刘浩洋 | `task: segment` 配置、掩码质量与后处理、box+mask 指标 | [live-fish-segmentation.md](./live-fish-segmentation.md) |
| `underwater` | 水下数据 | `modules/underwater/` | 潘宇恒 | 清洗、增强算法、数据集版本与 manifest（当前只有声明） | [underwater-data-processing.md](./underwater-data-processing.md) |

## 3. 接口契约（模块唯一对外入口）

每个模块的 `api.py` 必须提供：

```python
MODULE          # 模块代号，必须与控制程序注册表一致
TITLE           # 中文标题
OWNER           # 当前主责
TASK            # detect / segment / data
describe()                                   # -> dict 元信息
load_config(config_path=None, overrides=None)  # -> Config
train(config)                                # -> dict
evaluate(config, weights, split=None)        # -> dict
export(weights, output=None, **kwargs)       # -> dict
```

- `cls`/`seg` 全部实现；`underwater` 是数据模块，`train/evaluate/export` 声明为不支持并抛 `NotImplementedError`，`describe()` 返回 `status: not_implemented`。
- 控制程序会校验接口完整性：缺符号或 `MODULE` 与注册代号不一致会直接报错。

## 4. 控制程序（跨模块唯一调度入口）

```powershell
python training/control/run.py --list
python training/control/run.py --module cls --action describe
python training/control/run.py --module cls --action dry-run
python training/control/run.py --module seg --action train --config training/modules/segmentation/segmentation/configs/exp-002-usis10k-seg.yaml
python training/control/run.py --module cls --action train --override train.epochs=20
python training/control/run.py --module cls --action evaluate --weights runs/cls/exp-001/weights/best.pt
```

注册表在 `control/run.py` 的 `MODULES`；新增模块只改这张表，不动调度逻辑。

## 5. 框架包（`modules/classification/fish_train/`，seg 单向复用）

YOLO26 训练框架物理位于二分类模块内：`modules/classification/fish_train/` —— `config.py`（配置结构与校验）、`labels.py`（类别契约）、`seed.py`、`envinfo.py`、`engine/`（train/evaluate/export/run 循环）、`datasets/`（RAS-MortDB 等格式转换）。

- `cls`：直接使用本模块内的框架。
- `seg`：通过 `sys.path` 复用同一套框架（**唯一允许的方向性复用 seg → cls**），不得反向依赖；要改框架必须走跨模块 PR。
- `underwater`：只用 `labels.py` 的类别契约做数据校验，不做训练。

框架改动必须单独 PR，说明对三个模块的影响，并邀请各模块主责 review。详见 [model-training-strategy.md](./model-training-strategy.md)。

规则：模块只读；改动必须单独 PR，说明对三个模块的影响，并邀请各模块主责 review。详见 [model-training-strategy.md](./model-training-strategy.md)。

## 6. 模块之间怎么协作（数据契约）

- `underwater` 产出数据集版本（目录 + `data.yaml` + manifest），登记到 `docs/datasets/dataset-registry.md`。
- `cls`/`seg` 在自己配置里引用该路径（`--override data.root=...`），**不复制增强代码、不 import 对方模块**。
- 指标影响由 `cls`/`seg` 各自评估后反馈，`underwater` 只记录对照结果。

## 7. 统一输入和输出边界

输入记录：帧路径/宽高/媒体时间戳；数据集名称、版本、许可证、划分、来源；`live_fish`/`dead_fish`/`UNCERTAIN` 标签；水下场景属性（浑浊、反光、低照度、遮挡、密集鱼群）。

输出遵循推理契约：`schemaVersion`、`jobId`、`attemptId`、`timestampMs`、类别、置信度、坐标、可选 `trackId`、健康状态、大小单位。没有标定时只输出像素或相对大小。

## 8. 共同训练流程

1. 固定数据集版本、类别字典（`live_fish`=0、`dead_fish`=1，由 `labels.py` 统一提供）、切分方式、随机种子和固定样例。
2. 先用框架跑通 smoke 与真实数据前置检查。
3. 每次只改变一个主要变量；配置放本模块 `configs/`，命令和结果写入实验记录。
4. 顺序：各自模块基线 → 单变量实验 → 跨模块对照（固定其他变量）。
5. 评估指标、类别级表现、死鱼误报漏报、场景分层、速度、显存和结果视频可读性。
6. 导出权重、SHA256、评估 JSON 和固定样例；不把权重、数据集或视频提交到 Git。

## 9. 防覆盖规则

- 分支 `train/<cls|seg|underwater>-<短名>` 直接从 `main` 开、PR 直对 `main`；`model/framework` 已归档只读。
- 配置一实验一文件：`modules/<module>/configs/<cls|seg>-NNN-*.yaml`；基线在各自 `modules/<module>/configs/`。
- 结果目录 `runs/<cls|seg|underwater>/<exp-id>/`；实验记录一实验一文件；数据版本只追加。
- 不跨目录改代码，需要配合就开 Issue 由主责改。

## 10. 主要不包含内容

- 不负责视频解码、跟踪和带框视频渲染（`services/model-service`，见 [模型服务任务协议](../model-service-protocol.md)）。
- 不负责账号、任务、报告页面和对象存储（TypeScript 应用）。

## 11. 关联设计

- [活鱼死鱼二分类（cls）](./live-dead-classification.md)
- [活鱼实例分割（seg）](./live-fish-segmentation.md)
- [水下数据（underwater）](./underwater-data-processing.md)
- [框架包与调参规范](./model-training-strategy.md)
- [历史：死鱼识别](./dead-fish-recognition.md)（已并入 `cls`）
- [总体技术设计](../technical-design.md)
