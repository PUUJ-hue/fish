# EXP-001：RAS-MortDB 两类检测基线

## 1. 实验身份

- 实验编号：`EXP-001`
- 负责人：刘浩洋
- 审查人：待指定（潘宇恒 / 姜瀚镇）
- 业务模块：死鱼识别
- 横向能力：训练策略与超参、评估与推理交付
- 初始主责：刘浩洋
- 协作人：潘宇恒、姜瀚镇（以 Issue 指定为准）
- 对应详细设计：`docs/design/modules/dead-fish-recognition.md`
- 日期：2026-12-01
- Git commit：`7695ff1`（服务器运行的代码版本）
- 机器/GPU：matpool `px-wj-2`，NVIDIA GeForce RTX 4090 24 GB，驱动 560.35.03
- Conda 环境：`myconda`（**Python 3.12.4**，偏离约定的 `fish-py310`/3.10，原因见工作报告）
- Python/CUDA/PyTorch：3.12.4 / CUDA 12.4 / torch 2.6.0+cu124；ultralytics 8.4.223

## 2. 假设和变量

- 要验证的问题：RAS-MortDB 上能否用一个轻量检测器同时检出活鱼与死鱼，作为后续所有实验的比较起点。
- 基线实验编号：无（本实验即首个基线）
- 本次唯一主要变量：无（建立基线本身）
- 预期影响：得到 val/test 上的 mAP 与权重哈希，供后续单变量实验对照
- 不改变的变量：数据集版本、划分、输入尺寸、类别定义

## 3. 数据集

- 名称与版本：RAS-MortDB v1.0.0
- 原始来源与许可：Zenodo record `20631781`，CC BY 4.0，Copyright (c) 2026 Rakesh Ranjan；引用见 [登记表](../../datasets/dataset-registry.md)
- 文件校验：785,424,877 字节，MD5 `3a9a2a7fff2e180275b55ab2c42e20b4`（本机、服务器、Zenodo 三方一致）
- 类别列表：`live_fish`(0) / `dead_fish`(1)，由原始 `Live`/`Dead` 映射而来；映射依据是数据集自带权重里的 `names = {0: 'Dead', 1: 'Live'}`
- 标注格式：原始 YOLO 检测 txt（`class cx cy w h`），经 `training/scripts/prepare_ras_mortdb.py` 转换为 Ultralytics 目录
- train/val/test 划分：沿用数据集自带的 70:20:10
  - 源图 1400 / 400 / 200；图像文件 2800 / 400 / 200（train 含 2× 增强副本）
  - 框数 train `{live: 6418, dead: 4408}`、val `{734, 554}`、test `{310, 311}`
  - 空标注帧：train 56 / val 11 / test 5
- **泄漏说明（重要）**：按文件名中的「池号 + 拍摄日期」分组，共 52 组，其中 **40 组跨 train/valid/test**。原作者按单图随机切分，相邻帧落入不同集合。本实验指标因此偏乐观，不代表跨池/跨日期泛化。
- 水下场景覆盖：半商业 RAS，环境光 + 补光，图像统一 416×416；鱼体框中位 135 px（约占画面 10.5%）
- 数据增强：`hsv_h 0.015`、`hsv_s 0.7`、`hsv_v 0.4`、`scale 0.5`、`fliplr 0.5`，`mosaic 0`、`mixup 0`、`copy_paste 0`、`flipud 0`

## 4. 训练配置

```yaml
seed: 0
epochs: 10
batch_size: 4
learning_rate: 0.01          # SGD lr0
weight_decay: 0.0005
image_size: 416
optimizer: "SGD"
scheduler: "cosine (cos_lr=true, warmup_epochs=1.0)"
ema: false                   # 未启用；YOLO 内部另有自身策略
augmentation: ["hsv_h/s/v", "scale", "fliplr"]
pretrained: "yolo26n.pt (COCO)"
```

- 模型：`yolo26n`（1,069,151 参数级别的 n 档），初始化用 COCO 预训练权重
- AMP 开、`workers=8`、`device=0`、`batch=4`、`imgsz=416`
- 约 18 分钟跑完 10 epoch（700 iter/epoch，约 8 it/s）

启动命令：

```bash
bash training/scripts/run_all.sh \
  -c training/configs/exp-001-ras-mortdb.yaml \
  --python /root/miniconda3/envs/myconda/bin/python \
  --model /root/fish/weights/yolo26n.pt \
  --data-root /root/fish/data/ras-mortdb-yolo \
  --output-dir /root/fish/runs --workers 8 --device 0 --with-test
```

## 5. 结果

- 检测指标：

| 数据 | mAP50 | mAP50-95 | P | R |
|---|---|---|---|---|
| val | 0.91881 | 0.63607 | 0.87030 | 0.85369 |
| test | 0.91926 | 0.63400 | 0.87799 | 0.83783 |

- 类别级（mAP50-95）：val `live_fish 0.62508 / dead_fish 0.64707`；test `live_fish 0.63469 / dead_fish 0.63331`
- 死鱼误报与漏报：未单独统计（本轮只出类别级 mAP 与混淆矩阵，漏报代价分析列为待办）
- 场景分层：未做（数据无光照/浑浊标签，无法自动分层）
- 推理速度：val 0.63 ms/图、test 1.58 ms/图（含前后处理共约 1.9 / 3.8 ms）
- 显存占用：训练峰值约 906 MB（`nvidia-smi` 观测），GPU 利用率 58%
- 收敛：`train/box_loss` 1.33564 → 1.27845，`val/box_loss` 1.14546 → 1.08017（第 8→10 轮）
- 结果视频：无（静态数据集）
- 权重路径与 SHA256：`/root/fish/runs/exp-001-ras-mortdb/weights/best.pt`，`fc88a5e3b038d9ad1156b49f2a219e2a960cfc83bd12b38a3b498333e0d92ffd`
- ONNX：9,756,218 字节，opset 17，sha256 `48b72e9a46e46028cd46336dffb33118fe85004e816a45745da58d3d9d657ce0`

## 6. 结论

- 是否优于基线：无基线可比（本实验即基线）
- 证据：上表的 val/test 指标与权重哈希；run 目录内 `config.yaml`、`env.json`、`results.csv`、`metrics.jsonl`、`summary.json` 齐全
- 失败原因或限制：**划分存在帧级泄漏（40/52 组跨集合），指标不能作为跨池泛化证据**；训练环境为 Python 3.12 而非约定的 3.10；batch 4 远未用满 24 GB 显卡
- 下一步只验证什么：按「池+日期」整组重划后重跑同配置，比较两组差值，量化泄漏带来的高估幅度
- 是否允许进入候选模型：**否**。泄漏未修，只能作为流程基线，不得登记为生产候选模型

## 7. 复现检查

- [x] 新环境可创建（复用机器自带 myconda + 补装 ultralytics，记录在案）
- [x] 数据集版本可取得（Zenodo 20631781，md5 已核）
- [x] 启动命令可执行（已在 `px-wj-2` 上跑通）
- [x] 评估脚本和阈值已记录（`eval.conf=0.001`、`eval.iou=0.6`）
- [ ] 样例视频输出可播放（静态数据集，无视频）
- [x] 没有把数据、权重、凭证提交到仓库（权重只记哈希，数据在服务器与本机 artifacts）
