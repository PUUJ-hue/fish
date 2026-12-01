# training：YOLO26 鱼类检测/分割训练工程

AutoDL 上的训练工程，基于 Ultralytics YOLO26。**同一套共享框架同时支持检测和分割**，用
`task` 切换；三个模块用不同的配置和命令行参数跑各自的实验。

推理服务（`services/model-service`）复用这里的数据类别和评估口径，但不在这里实现。

## 三个模块（一人一个，按文件夹隔离）

| 代号 | 模块 | 文件夹 | 初始主责建议 |
|---|---|---|---|
| `cls` | 活鱼死鱼二分类（检测） | [`modules/classification/`](./modules/classification/README.md) | 刘浩洋（已提交基线框架） |
| `seg` | 活鱼实例分割 | [`modules/segmentation/`](./modules/segmentation/README.md) | 潘宇恒 |
| `aug` | 水下数据增强与处理算法 | [`modules/augmentation/`](./modules/augmentation/README.md) | 姜瀚镇 |

主责可变，以 Issue 认领为准。每个模块的 README 写明自己的边界、目录、配置前缀和评估要求；
**改代码只碰自己的模块文件夹**，共享框架只读。

## 共享框架（只读，改动需要跨模块 PR）

```text
src/fish_train/
├─ config.py      # 配置结构与校验、CLI 覆盖
├─ labels.py      # 类别契约：live_fish=0、dead_fish=1
├─ seed.py        # 随机种子
├─ envinfo.py     # 环境信息采集
├─ engine/        # train / evaluate / export / run 循环
└─ datasets/      # RAS-MortDB 等数据转换公共逻辑
scripts/          # 共享入口：train.py / evaluate.py / export.py / run_all.sh
tests/            # 配置、覆盖、CSV、数据转换测试
```

这些是三个模块的共同依赖，由框架维护者（当前为提交者刘浩洋）负责；其他模块**只读**。
需要改（例如给 `aug` 加增强钩子、给 `cls` 加指标输出）时，单独开 PR，写明对另外两个模块的影响，并邀请对应主责 review。

## 松耦合规则

1. **分支**：`train/<cls|seg|aug>-<短名>`，直接从最新 `main` 开，PR 直接对 `main`。
   `model/framework` 已归档只读，不再作为起点。
2. **配置**：一实验一文件，放本模块 `configs/<module>-NNN-*.yaml`，禁止追加到别人的配置。
   现有 `configs/exp-001-ras-mortdb.yaml`（二分类）、`configs/exp-002-usis10k-seg.yaml`（分割）作为基线保留，新实验按模块前缀命名。
3. **结果**：`runs/<cls|seg|aug>/<exp-id>/`，不要写进别人的 run 目录。
4. **实验记录**：`docs/model/EXP-NNN-<短名>.md`，一实验一文件，写明模块代号、数据集版本、配置路径、命令和指标。
5. **数据版本**：`docs/datasets/dataset-registry.md` 只追加，不改已有条目；增强产物登记为新版本或 manifest。
6. **跨模块改动**：需要改共享框架或别人的模块时，先开 Issue 说明，由对方主责改，不直接 edit。

## 类别契约（固定，不要各模块各写一套）

- `live_fish`（0）：活鱼，二分类检测 + 分割。
- `dead_fish`（1）：死鱼，只检测，**永远不输出掩码**。

分割模型只在活鱼上有掩码监督；落地时检测先出框，只有 `live_fish` 的框送进分割模型。
类别顺序由 `src/fish_train/labels.py` 统一提供，`data.yaml` 的 `names` 必须一致，禁止按字母序猜。

## 目录

```text
training/
├─ modules/                    # 三个模块的工作空间（每个模块一个文件夹）
│  ├─ classification/          # cls：二分类
│  ├─ segmentation/            # seg：分割
│  └─ augmentation/            # aug：水下算法
├─ configs/                    # 共享基线配置（exp-001 二分类、exp-002 分割、smoke）
├─ scripts/                    # 共享入口脚本
├─ src/fish_train/             # 共享框架（只读）
├─ tests/                      # 共享框架测试
└─ requirements.txt
```

模块详细设计（`docs/design/modules/`）：

- `model-image-understanding.md`（总模块）
- `live-dead-classification.md`（`cls`）
- `live-fish-segmentation.md`（`seg`）
- `underwater-data-processing.md`（`aug`）
- `model-training-strategy.md`（共享框架与调参规范）
- `dead-fish-recognition.md`（历史，已并入 `cls`）
