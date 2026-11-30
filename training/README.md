# training：鱼类检测训练工程

本目录是 AutoDL 上的 Python 训练工程，只负责数据读取、训练、评估和权重导出。推理服务（`services/model-service`）复用同一份数据契约和评估口径，但不在这里实现。

当前版本是框架骨架：训练循环、评估脚本、权重导出、数据划分和防泄漏检查已经可用；具体模型结构和超参数要等数据集版本固定后按实验记录逐步验证。

## 目录

```text
training/
├─ configs/                    # 训练配置，一次实验一个文件
├─ src/fish_train/             # 代码包
│  ├─ config.py                # 配置加载、字段校验、快照输出
│  ├─ labels.py                # 类别字典与健康状态定义
│  ├─ seed.py                  # 随机种子与 DataLoader worker 初始化
│  ├─ envinfo.py               # 环境、Git commit、GPU 版本记录
│  ├─ data/                    # manifest 校验、划分防泄漏、Dataset、增强
│  ├─ models/                  # 检测模型构建，扩展点在这里
│  ├─ engine/                  # 训练循环、评估、EMA、checkpoint
│  ├─ metrics/                 # 纯 Python 检测指标，不依赖 torch
│  └─ export/                  # ONNX 导出与校验
├─ scripts/                    # 命令行入口
└─ tests/                      # 单元测试，不依赖 torch 和 GPU
```

## 环境

与 [技术设计 7.1 节](../docs/design/technical-design.md) 一致：

```powershell
conda create -n fish-py310 python=3.10 -y
conda activate fish-py310
# AutoDL 镜像自带 CUDA 版 PyTorch 时跳过 torch/torchvision
pip install -r training/requirements.txt
```

训练前必须记录 GPU 型号、CUDA、PyTorch 版本和代码 commit。`scripts/train.py` 会把它们写进 run 目录的 `env.json`。

## 数据契约

原始视频和图片不提交仓库，只在 `docs/datasets/manifests/` 保存清单和版本信息。训练读取的 manifest 是 JSONL，一行一帧：

```json
{"frameId":"self-v001#000123","videoId":"self-v001","pondId":"A-01","batchId":"2026-11-30",
 "imagePath":"v001/000123.jpg","timestampMs":4920,"width":1920,"height":1080,
 "scene":["low_light"],
 "boxes":[{"xyxy":[120.0,88.0,220.5,190.0],"class":"fish","health":"SUSPECTED_DEAD",
           "trackId":"t7","occluded":0.2}]}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `frameId` | 是 | 全局唯一，建议 `<videoId>#<帧序号>` |
| `videoId` | 是 | 划分默认按它分组 |
| `imagePath` | 是 | 相对 `data.root` 的路径 |
| `width` / `height` | 是 | 原图像素尺寸，用于框越界校验 |
| `boxes` | 是 | 可以是空数组（负样本帧） |
| `timestampMs` | 否 | 媒体真实时间戳，可变帧率视频不能只写帧号 |
| `scene` | 否 | 场景标签，评估按它分层 |
| `boxes[].xyxy` | 是 | 像素坐标 `[x1,y1,x2,y2]`，左上右下 |
| `boxes[].class` | 是 | 必须属于 `data.classes` |
| `boxes[].health` | 否 | `LIVE` / `SUSPECTED_DEAD` / `UNCERTAIN` |
| `boxes[].occluded` | 否 | 0~1 遮挡比例 |

未标定的图像只允许输出像素或相对尺寸，manifest 里不出现厘米字段。

## 划分与防泄漏

`src/fish_train/data/split.py` 按 `videoId`（可改成 `pondId` 或 `batchId`）整组划分，同一视频的相邻帧不会同时落到 train 和 val。评估前会再跑一次分组冲突检查，冲突直接报错，不静默继续。

## 命令

```powershell
# 1. 校验 manifest 并统计类别、健康状态和场景分布
python training/scripts/evaluate.py --config training/configs/baseline.yaml --check-data

# 2. 训练（会在 runs/<name>-<时间戳>/ 下保存 config.yaml、env.json、metrics.jsonl、checkpoints）
python training/scripts/train.py --config training/configs/baseline.yaml

# 3. 用验证集或测试集评估指定权重
python training/scripts/evaluate.py --config training/configs/baseline.yaml `
  --checkpoint runs/exp-001-baseline-20261130-1200/checkpoints/best.pt --split test

# 4. 导出 ONNX，并写出 sha256 与元信息
python training/scripts/export.py --config training/configs/baseline.yaml `
  --checkpoint runs/exp-001-baseline-20261130-1200/checkpoints/best.pt
```

`configs/smoke.yaml` 是极小配置，用于在 CPU 上验证整条链路能跑通，结果不能写进实验结论。

## 数据下载

Zenodo 等站点对单连接限速、对共享出口 IP 可能直接 403。`scripts/fast_download.py` 用多连接分段下载绕过单连接限速，已存在的分片会跳过，可重复运行续传：

```powershell
python training/scripts/fast_download.py <url> <out_path> <total_bytes> [workers] [chunk_mb]
```

下完必须核对发布方给出的 md5/sha256，核对不过就不要进训练。

## 单元测试

```powershell
python -m pytest training/tests -q
```

测试只覆盖配置、manifest 校验、划分和指标计算，不导入 torch，因此不需要 GPU。

## 权重导出

导出 ONNX 后要用 onnxruntime 跑一张样例图，确认输出能解析、长度一致；校验失败脚本直接返回非零退出码。

导出约定：

- 单图输入 `(1, 3, H, W)`，输出 `boxes` / `scores` / `labels` 三个张量。
- 走 TorchScript 追踪（`dynamo=False`）。新版 dynamo 导出器会在 NMS 的 data-dependent 分支上失败，换 torch 版本后要重新验证。
- 导出产物旁边写一份同名 `.json`，记录 `sha256`、字节数、opset 和校验结果，模型版本登记表直接引用它。

## 与实验记录的关系

每个 run 目录都要能对上 `docs/model/EXP-YYYYMMDD-序号-短名.md`：实验编号、数据集版本、唯一变量、指标、权重 SHA256、固定样例视频。`metrics.jsonl` 只有原始数值，没有任何“效果更好”之类的判断。

## 当前不包含

- 健康状态（死鱼）分类头：baseline 只做检测；`SUSPECTED_DEAD` 目前作为标注属性透传，不参与损失。
- 跟踪和多帧判定：在推理服务里做，训练工程不重复实现。
- 分割模型、模型融合、TensorRT 加速：按技术设计 7.2 节排在结构与导出实验阶段。ONNX 导出脚本已可用，但它不等于已验证的推理性能。
- 推理服务的 HTTP 契约和叠加视频渲染：属于 `services/model-service`。
