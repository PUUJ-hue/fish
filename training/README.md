# training：YOLO26 鱼类检测/分割训练工程

AutoDL 上的训练工程，基于 Ultralytics YOLO26。**一套共享内核 + 三个功能模块 + 一个控制程序**；
每个功能模块是一个独立文件夹，只暴露接口，模块之间不互相 import。

推理服务（`services/model-service`）复用这里的数据类别和评估口径，但不在这里实现。

## 结构

```text
training/
├─ framework/                 # 共享内核（只读）：配置、类别契约、训练/评估/导出循环、数据转换
│  └─ fish_train/
├─ modules/                   # 功能模块：一个模块 = 一个主文件夹 = 一套接口
│  ├─ classification/         # cls   活鱼死鱼二分类      （主责：姜瀚镇）
│  │  ├─ api.py
│  │  ├─ configs/
│  │  └─ README.md
│  ├─ segmentation/           # seg   活鱼实例分割        （主责：刘浩洋）
│  │  ├─ api.py
│  │  ├─ configs/
│  │  └─ README.md
│  └─ underwater/             # underwater 水下数据        （主责：潘宇恒，目前只有接口声明）
│     ├─ api.py
│     ├─ configs/
│     └─ README.md
├─ control/                   # 控制程序：按模块代号加载接口并调度（模块之间不互相 import）
│  └─ run.py
├─ configs/                   # 共享基线配置（exp-001 二分类、exp-002 分割、smoke）
├─ scripts/                   # 共享脚本（底层工具，属于内核侧）
├─ tests/                     # 内核测试
└─ requirements.txt
```

## 隔离与接口化（设计原则）

1. **一个功能模块 = 一个主文件夹**，只通过 `api.py` 对外暴露能力。
2. **模块之间不互相 import**；需要跨模块的动作由 `control/run.py` 调用接口完成。
3. **共享内核对模块只读**：`framework/fish_train/` 不含业务逻辑，模块不能改它；要改单独 PR。
4. **模块之间通过数据契约协作**：`underwater` 只产出数据集版本 + manifest，`cls`/`seg` 在自己配置里引用数据路径。

### 统一接口契约

每个模块的 `api.py` 必须提供：

```python
MODULE          # 模块代号，必须与控制程序注册表一致
TITLE / OWNER / TASK
describe()                                  # -> dict
load_config(config_path=None, overrides=None)  # -> Config
train(config)                               # -> dict
evaluate(config, weights, split=None)       # -> dict
export(weights, output=None, **kwargs)      # -> dict
```

`underwater` 是数据模块，`train/evaluate/export` 声明为不支持并抛 `NotImplementedError`，
由控制程序的 `--list`/`describe` 显示其 `status: not_implemented`。

### 控制程序

```powershell
python training/control/run.py --list
python training/control/run.py --module cls --action dry-run
python training/control/run.py --module seg --action train --config training/configs/exp-002-usis10k-seg.yaml
python training/control/run.py --module cls --action train --override train.epochs=20
python training/control/run.py --module cls --action evaluate --weights runs/cls/exp-001/weights/best.pt
```

新增模块只改 `control/run.py` 里的 `MODULES` 注册表，不动调度逻辑。

## 分支与防覆盖规则

1. **分支**：`train/<cls|seg|underwater>-<短名>`，直接从最新 `main` 开，PR 直接对 `main`。
   `model/framework` 已归档只读，不再作为起点。
2. **配置**：一实验一文件，放本模块 `configs/<module>-NNN-*.yaml`，禁止追加到别人的配置。
   现有 `configs/exp-001-ras-mortdb.yaml`（二分类）、`configs/exp-002-usis10k-seg.yaml`（分割）是共享基线，保留原位。
3. **结果**：`runs/<cls|seg|underwater>/<exp-id>/`，不要写进别人的 run 目录。
4. **实验记录**：`docs/model/EXP-NNN-<短名>.md`，一实验一文件，写明模块代号。
5. **数据版本**：`docs/datasets/dataset-registry.md` 只追加，不改已有条目。
6. **跨模块改动**：先开 Issue 说明，由对方主责改，不直接 edit 对方的文件夹。

## 类别契约（固定）

- `live_fish`（0）：活鱼，二分类检测 + 分割。
- `dead_fish`（1）：死鱼，只检测，**永远不输出掩码**。

类别顺序由 `framework/fish_train/labels.py` 统一提供，`data.yaml` 的 `names` 必须一致，禁止按字母序猜。

## 运行前

- 训练/评估/导出统一用控制程序（没有第二套入口）：

  ```powershell
  python training/control/run.py --module cls --action train --config training/configs/exp-001-ras-mortdb.yaml
  python training/control/run.py --module cls --action evaluate --weights runs/cls/exp-001/weights/best.pt
  python training/control/run.py --module cls --action export --weights runs/cls/exp-001/weights/best.pt
  ```

- 数据准备工具在 `tools/`（不是训练入口）：`prepare_ras_mortdb.py`（转数据集）、`make_smoke_dataset.py`（合成 smoke 数据）、`fast_download.py`（下载）。
- 依赖见 `requirements.txt`；本地没有 GPU 时跑内核测试与接口自检：

  ```powershell
  python -m pytest training/tests            # 有 pytest 时
  python training/tests/test_module_contract.py   # 无 pytest 也能跑
  ```

模块详细设计（`docs/design/modules/`）：

- `model-image-understanding.md`（总模块与接口化架构）
- `live-dead-classification.md`（`cls`）
- `live-fish-segmentation.md`（`seg`）
- `underwater-data-processing.md`（`underwater`）
- `model-training-strategy.md`（共享内核与调参规范）
- `dead-fish-recognition.md`（历史，已并入 `cls`）
