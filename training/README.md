# training：YOLO26 鱼类检测与分割训练工程

AutoDL 上的训练工程，基于 Ultralytics YOLO26。**同一套代码同时支持检测和分割**，用
`task` 切换；不同成员用同一个框架、不同的配置和命令行参数跑各自的实验。

推理服务（`services/model-service`）复用这里的数据类别和评估口径，但不在这里实现。

## 模型模块与可变分工

刘浩洋已经提交了本目录的 YOLO26 检测/分割共享 baseline 框架，包括配置校验、训练/评估/导出脚本、数据转换和 CPU smoke 测试。这个历史事实需要保留，但不把后续工作永久分配给刘浩洋。

模型组三人共同维护“模型训练/图像识别总模块”，当前拆成两个业务子模块和四类横向能力：

| 模块 | 当前工作边界 | 当前参考配置/产物 | 主责规则 |
|---|---|---|---|
| 正常鱼类分割 | `live_fish` 检测/实例分割、掩码质量、分割大小基础 | `configs/exp-002-usis10k-seg.yaml` | 每个迭代由 Issue 临时认领，可多人协作 |
| 死鱼识别 | `dead_fish` 检测/识别、健康状态、疑似死亡和误报漏报 | `configs/exp-001-ras-mortdb.yaml` | 先完成识别口径，再决定检测/分类/规则组合 |
| 训练策略与超参数 | learning rate、epoch、batch、imgsz、weight、EMA、Cosine、warmup、模型层调整 | 新建 `configs/exp-00X-*.yaml` | 属于横向能力，不固定给某一个人 |
| 水下数据增强与处理 | 颜色、浑浊、反光、折射、低照度、遮挡和数据处理策略 | 在实验配置中记录增强参数 | 与两个业务子模块共享，必须记录对照实验 |
| 评估与推理交付 | 指标、固定样例、权重导出、结果契约和视频侧验证 | `eval-2.0`、run 产物 | 可由任一成员认领，接口变化需通知程鹏炜 |

初始主责只是当前 Issue 的协调人，不是永久职责。每个 Issue/PR 必须写清 `业务模块`、`横向能力`、`初始主责`、`协作人` 和 `交付物`；分工变化在 Issue 中记录即可。人工标注不作为专门分工，团队只维护数据来源、已有标签格式、版本、划分和质量检查。

两个业务子模块遵循同一套训练规范：Python 3.10/AutoDL 环境记录、固定 seed、数据版本、按视频/池塘/批次切分、单变量实验、统一评估、权重哈希、固定样例和 PNG 证据。模块详细设计见：

- `docs/design/modules/model-image-understanding.md`
- `docs/design/modules/live-fish-segmentation.md`
- `docs/design/modules/dead-fish-recognition.md`
- `docs/design/modules/model-training-strategy.md`
- `docs/design/modules/underwater-data-processing.md`

类别只有两个，顺序就是 YOLO 的类别 id：

- `live_fish`（0）：活鱼，检测 + 分割。
- `dead_fish`（1）：死鱼，只检测。

分割模型只在活鱼上有掩码监督。死鱼没有公开掩码数据，也没有要求标，所以
**死鱼永远不输出掩码**；落地时检测模型先出框，只有 `live_fish` 的框送进分割模型。

## 目录

```text
training/
├─ configs/                    # 一次实验一个 yaml
│  ├─ exp-001-ras-mortdb.yaml  # 两类检测
│  ├─ exp-002-usis10k-seg.yaml # 活鱼分割
│  ├─ smoke.yaml               # CPU 自检（分割）
│  └─ smoke-detect.yaml        # CPU 自检（检测）
├─ src/fish_train/
│  ├─ config.py                # 配置结构、严格校验、覆盖参数、train 参数翻译
│  ├─ labels.py                # 两类字典与 RAS-MortDB 类别映射
│  ├─ envinfo.py               # python/torch/ultralytics/GPU/git commit
│  ├─ seed.py
│  ├─ datasets/
│  │  ├─ ras_mortdb.py         # 原始包 → Ultralytics 两类检测数据集
│  │  ├─ source_key.py         # 去 .rf.<hash> 后的源图键与跨集合泄漏检查
│  │  └─ yolo_yaml.py          # 生成 data.yaml
│  └─ engine/
│     ├─ run.py                # run 目录、results.csv → metrics.jsonl、sha256
│     ├─ train.py              # 训练 + 证据落盘
│     ├─ evaluate.py           # val → 统一 eval JSON（eval-2.0）
│     └─ export.py             # ONNX + 哈希
├─ scripts/
│  ├─ prepare_ras_mortdb.py
│  ├─ train.py / evaluate.py / export.py
│  ├─ run_all.sh               # 一条命令跑完四步（推荐）
│  ├─ train.sh                 # 只训练
│  └─ fast_download.py         # 大文件多连接下载
└─ tests/                      # 39 个用例，不依赖 ultralytics 和 GPU
```

## 环境

AutoDL 镜像一般已带 CUDA 版 torch，装 ultralytics 时不要让它重装 torch：

```powershell
pip install -r training/requirements.txt
python -c "import torch, ultralytics; print(torch.__version__, ultralytics.__version__)"
```

## 数据

Ultralytics 认标准目录，`data.yaml` 的 `path` 指向数据集根：

```text
<data-root>/
├─ images/{train,val,test}/
├─ labels/{train,val,test}/        # 检测：class cx cy w h；分割：class x1 y1 x2 y2 ...
└─ data.yaml                       # path / train / val / test / names
```

`names` 必须与 `labels.CLASSES` 一致，否则类别会静默学错。`yolo_yaml.py` 只从
`labels.CLASSES` 取类别，不接受调用方另传一套顺序。

RAS-MortDB 原始包只有框，用下面的命令转成两类检测数据集：

```powershell
python training/scripts/prepare_ras_mortdb.py `
  --source /root/autodl-tmp/fish/data/ras-mortdb/PA-RRanjan-RAS-MortDB-0b34f1f `
  --out /root/autodl-tmp/fish/data/ras-mortdb-yolo
```

转换器做三件容易出错的事：

1. 类别重映射：原 `0/1` → `dead_fish/live_fish` 由 `labels.RAS_MORTDB_SOURCE_TO_TARGET` 决定，
   不按字母序猜；包内没有 `data.yaml`，**训练前必须抽图核对一次**。
2. 源图键去重：去掉 `.rf.<hash>` 后检查 train/valid/test 的源图交集，有重叠直接报错退出。
3. 空标注保留：负样本帧照样落盘，不删。

## 命令行

所有脚本共用一套参数：`--config` 指定基线 yaml，其余参数只覆盖本次要改的字段。

| 参数 | 覆盖的字段 | 例 |
|---|---|---|
| `--task` | `task` | `--task segment`（同时自动换成 `-seg` 结构文件） |
| `--model` | `model.weights` | `--model yolo26s-seg.pt` |
| `--imgsz` | `model.imgsz` | `--imgsz 640`（必须是 32 的倍数） |
| `--epochs` `--batch` `--lr0` `--optimizer` | `train.*` | `--epochs 30 --batch 8` |
| `--workers` `--device` | `train.*` | `--device 0` / `--device cpu` |
| `--seed` `--name` `--output-dir` | `run.*` | `--name exp-003-ema` |
| `--data-root` `--data-yaml` | `data.*` | `--data-root /root/autodl-tmp/fish/data/x` |
| `--conf` `--iou` `--split` | `eval.*` | `--split test` |
| `--set KEY=VALUE` | 任意字段 | `--set train.patience=20 --set augment.mosaic=0.5` |

`--set` 按当前字段类型解释：整数、浮点、布尔、列表（逗号分隔）都不会被悄悄写成字符串。
覆盖后会重新跑一遍校验，非法组合立刻报错。

一个人出一份配置、用不同参数跑对照实验：

```powershell
# 检测基线
python training/scripts/train.py -c training/configs/exp-001-ras-mortdb.yaml

# 同框架切分割
python training/scripts/train.py -c training/configs/exp-001-ras-mortdb.yaml `
  --task segment --model yolo26n-seg.pt `
  --data-root /root/autodl-tmp/fish/data/usis10k-seg --epochs 30 --name exp-002-seg

# 只改一个变量做消融
python training/scripts/train.py -c training/configs/exp-001-ras-mortdb.yaml `
  --set augment.mosaic=0.5 --name exp-003-mosaic
```

`--dry-run` 只打印解析后的配置，不训练——分工时先对齐参数最快的方式。

## sh 自动化脚本

服务器上一条命令跑完「环境检查 → 数据准备 → 训练 → 评估 → 导出」：

```bash
# 最简：用现成数据集直接训练
bash training/scripts/run_all.sh -c training/configs/exp-001-ras-mortdb.yaml

# 第一次跑：顺手把原始包转成 YOLO 数据集
bash training/scripts/run_all.sh -c training/configs/exp-001-ras-mortdb.yaml \
  --raw /root/autodl-tmp/fish/data/ras-mortdb/PA-RRanjan-RAS-MortDB-0b34f1f \
  --data-root /root/autodl-tmp/fish/data/ras-mortdb-yolo

# 切分割、改超参、跑完再在 test 上评估
bash training/scripts/run_all.sh -c training/configs/exp-002-usis10k-seg.yaml \
  --task segment --epochs 30 --batch 8 --device 0 --with-test

# 换解释器（AutoDL 常见）
FISH_PYTHON=/root/miniconda3/envs/fish-py310/bin/python \
  bash training/scripts/run_all.sh -c training/configs/exp-001-ras-mortdb.yaml
```

脚本行为：

- 未识别的参数原样转发给三个阶段，所以 `--set`、`--name` 之类不用重复写。
- 有 `--skip-train` / `--skip-eval` / `--skip-export`，可以只补跑某一段；
  `--skip-train` 时用 `FISH_RUN_DIR=<已有 run 目录>` 指定权重来源。
- 训练日志同时写 `training/last-train.log`（已 gitignore），崩溃时直接看它。
- run 目录由训练脚本回写指针文件确定，不靠猜目录名。

只跑训练用 `train.sh`，参数完全一致：

```bash
bash training/scripts/train.sh -c training/configs/exp-001-ras-mortdb.yaml --epochs 3
```

## run 目录产物

```text
runs/<name>/
├─ weights/{best.pt,last.pt}    # 同目录记 sha256 到 summary.json
├─ config.yaml                  # 本次实际生效的配置（含命令行覆盖）
├─ env.json                     # python/torch/ultralytics/GPU/git commit
├─ results.csv                  # Ultralytics 原始逐 epoch 指标
├─ metrics.jsonl                # 上面的逐行 JSON 版本
├─ summary.json                 # run 路径、权重哈希、末轮指标
├─ eval-val.json / eval-test.json
├─ export/model.onnx(+.json)    # 导出产物与哈希
└─ Box*/Mask*_curve.png、confusion_matrix.png、val_batch*_pred.jpg
```

## 评估口径

`eval-2.0`，检测和分割同一个结构：

```json
{"schemaVersion":"eval-2.0","task":"segment","split":"val","classes":["live_fish"],
 "box":{"map50":0.0,"map50_95":0.0,"perClass":{"live_fish":0.0},"precision":0.0,"recall":0.0},
 "mask":{"map50":0.0,"map50_95":0.0,"perClass":{"live_fish":0.0}},
 "speedMs":{"preprocess":0.05,"inference":16.2,"postprocess":0.9},
 "weights":{"path":"...best.pt","sha256":"..."}}
```

`task=detect` 时 `mask` 为 `null`——没算过的东西不写 0。所有数字都来自
`model.val()`，框架不做二次统计。

## 单元测试

```powershell
python -m pytest training/tests -q
```

覆盖配置校验与命令行覆盖、RAS-MortDB 转换（类别重映射、坐标校验、空标注、泄漏拦截）、
源图键、eval 归一化和 results.csv 解析。不导入 ultralytics 和 torch，所以没 GPU 也能跑。

## 已知限制

- `fish-py310`（Python 3.10）在 AutoDL 上因镜像源超时没建成，当前用 `python 3.12 + torch 2.8.0+cu128`
  验证；换环境要重装依赖。
- 分割只用公开数据训练，**没有我们养殖池的掩码标注**，指标不代表现场效果；落地前必须补少量本地标注。
- `yolo26n-seg.pt` 等官方权重在第一次使用时才下载，离线机器用 `.yaml` 结构文件从头训。
- 只有检测/分割两个任务；跟踪、叠加视频渲染在 `services/model-service` 里做。
