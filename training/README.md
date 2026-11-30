# training/ — 模型训练工程

鱼类健康状态检测的训练与评估代码。当前只做**单阶段目标检测**（`LIVE` / `SUSPECTED_DEAD`），
不做跟踪、不做尺寸测量——那两项在推理服务里，不在训练工程里。

## 目录

```text
training/
├─ configs/                 实验配置，一份 yaml 对应一次实验
│  ├─ exp-20261130-01-official-split.yaml    复核官方划分（用发布权重，不训练）
│  └─ exp-20261130-02-grouped-split.yaml     按组重划分后自训练基线
├─ src/
│  ├─ dataset.py            原始数据 → YOLO 目录（支持按组划分 / passthrough）
│  ├─ check_split_leakage.py 核查数据集自带划分是否「同组跨划分」
│  ├─ train.py              训练入口（ultralytics）
│  ├─ evaluate.py           在指定划分上评估，导出 metrics.json
│  ├─ report.py             把结果渲染成实验记录 markdown
│  └─ predict_demo.py       抽几张测试图跑推理，拼成联系表做肉眼抽检
└─ runs/                    训练产物（git 忽略）
```

## 环境

Python 3.10+，需要 GPU（CPU 能跑但没必要）。依赖见 `requirements.txt`。

```bash
python -m pip install -r training/requirements.txt
```

本机实测：Python 3.14.3 / torch 2.11.0+cu128 / ultralytics 8.4.223 / RTX 4060 Laptop 8 GB。

## 完整流程

```bash
# 0) 数据集：官方自带划分 → 只生成 data.yaml，不复制文件
python training/src/dataset.py --mode passthrough \
    --raw /path/to/RAS-MortDB/dataset --out /path/to/yolo-official --names "Dead,Live"

# 1) 核查这套划分有没有泄漏（强烈建议每次都查）
python training/src/check_split_leakage.py --data /path/to/yolo-official/data.yaml \
    --group-regex "(tl_\d+)_\d+_(\d{8})"

# 2) 防泄漏划分：按「桶号+日期」整组重划分
python training/src/dataset.py --raw /path/to/RAS-MortDB/dataset \
    --out /path/to/yolo-grouped --group-regex "(tl_\d+)_\d+_(\d{8})" --names "Dead,Live"

# 3) 训练
python training/src/train.py --config training/configs/exp-20261130-02-grouped-split.yaml

# 4) 评估 + 生成实验记录
python training/src/evaluate.py --config training/configs/exp-20261130-02-grouped-split.yaml --split test
python training/src/report.py   --config training/configs/exp-20261130-02-grouped-split.yaml

# 5) 肉眼抽检
python training/src/predict_demo.py --weights training/runs/<exp>/weights/best.pt \
    --images /path/to/yolo-grouped/images/test --out /tmp/peek
```

## 划分原则（重要）

**按组划分，不按图片随机划分。** 同一段视频（或同一养殖桶同一天的连拍）的相邻帧高度相似，
随机划分会把「几乎一样的图」同时放进训练集和测试集，让 mAP 虚高，而且**不会报错**。

`dataset.py` 的组键默认取图片所在目录名，可用 `--group-regex` 从文件名提取（支持捕获组，
多个组会用 `_` 拼起来）。RAS-MortDB 的文件名是 `tl_<桶号>_<帧号>_<日期>_<时间>_jpg.rf.<hash>.jpg`，
所以用 `--group-regex "(tl_\d+)_\d+_(\d{8})"` 得到「桶号_日期」。

## 离线环境的两处坑

1. **预训练权重**：`yolo11n.pt` 默认从 GitHub 拉。网络不通时先手工下载，再用
   `--model /path/to/yolo11n.pt` 覆盖配置里的路径。
2. **project 路径**：配置里的 `project` 会被转成绝对路径再交给 ultralytics。
   如果不转，ultralytics 会把相对路径挂到它自己的 `runs_dir` 下，产物跑到
   `runs/detect/training/runs/...` 这种奇怪位置，和配置写的地方对不上。

## 不允许的做法

- 用测试集调参、挑最好的 epoch 再报测试集指标；
- 训练集和测试集共享同一段视频、同一个养殖桶同一天；
- 只报 mAP 不报数据集版本、权重哈希和随机种子；
- 没跑就写指标。
