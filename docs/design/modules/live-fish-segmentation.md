# 活鱼实例分割模块详细设计（`seg`）

## 1. 目标和边界

目标是识别正常活鱼 `live_fish`，输出检测框和实例掩码，供后续跟踪、数量统计、大小估计和标注视频使用。

- **负责**：分割任务配置、掩码质量与后处理、box+mask 指标、分割结构与预训练权重选择、分割实验记录。
- **不负责**：死鱼识别与二分类（`cls`）、水下数据与增强（`underwater`）、框架（本模块内 `fish_train/`）、跟踪与带标注视频渲染（`model-service`）。
- **首版不做**：死鱼掩码、鱼类品种细分类、厘米级体积测量、跨帧跟踪、最终叠加渲染。

工作空间：`training/modules/segmentation/`。**主责（初始建议）：刘浩洋**；自带一份 `fish_train` 框架（与 `cls` 各自独立维护），接口形状与 `cls` 相同，只是 `task: segment`、数据和指标不同。

## 2. 接口（模块唯一对外入口）

`api.py` 提供与 `cls` 相同的契约，由 `training/control/run.py` 调用，其它模块不 import：

| 符号 | 作用 |
|---|---|
| `MODULE="seg"` / `TITLE` / `OWNER` / `TASK="segment"` | 模块元信息 |
| `describe()` | 元信息 + 默认配置路径 |
| `load_config(config_path=None, overrides=None)` | 解析配置 |
| `train(config)` | 训练（返回含 box/mask 的指标摘要） |
| `evaluate(config, weights, split=None)` | 评估 |
| `export(weights, output=None, **kwargs)` | 导出 ONNX |

```powershell
python training/control/run.py --module seg --action describe
python training/control/run.py --module seg --action dry-run
python training/control/run.py --module seg --action train --config training/modules/segmentation/segmentation/configs/exp-002-usis10k-seg.yaml
```

## 3. 输入和数据

- 任务使用 `task: segment`，基线配置 `training/modules/segmentation/segmentation/configs/exp-002-usis10k-seg.yaml`。
- 数据目录遵循 Ultralytics 的 `images/{train,val,test}`、`labels/{train,val,test}` 和 `data.yaml`。
- `data.yaml` 类别必须只有 `live_fish`；类别顺序由 `modules/classification/fish_train/labels.py` 决定，不按字母序猜。
- 数据划分按视频、池塘或拍摄批次切分，不能把同一视频相邻帧随机拆到不同集合。
- 公开水下掩码数据（USIS10K 一类）只能作为训练起点；最终必须用养殖池固定样例验证域差异。
- 死鱼没有掩码数据也没有标注要求，**死鱼永远不输出掩码**；落地时检测先出框，只有 `live_fish` 的框进分割模型。

## 4. 目录与配置

```text
training/modules/segmentation/
├─ README.md
├─ api.py                  # 唯一对外接口
├─ configs/seg-NNN-*.yaml  # 本模块新实验；一实验一文件
└─ src/                    # 可选：掩码质量检查、后处理脚本
```

- 结果目录：`runs/seg/<exp-id>/`（不入库）
- 实验记录：`docs/model/EXP-NNN-<短名>.md`，写明模块代号 `seg`
- 分支：`train/seg-<短名>`，直接从最新 `main` 开，PR 直对 `main`

## 5. 模型和产物

基线使用 YOLO26 segmentation 结构（`yolo26n-seg.yaml`），依赖和许可证允许时可换 `yolo26n-seg.pt` 预训练权重。每次运行必须保存：

- 实际生效的 YAML 和命令；
- 环境信息、Git commit、数据集版本和随机种子；
- box/mask 指标、推理速度、显存占用；
- `best.pt`、SHA256、评估 JSON 和固定样例预测图/视频关键帧。

## 6. 验收口径

- smoke 分割链路可以训练、评估和导出。
- `training/control/run.py --module seg --action describe/dry-run` 正常返回。
- 真实实验同时记录 box 与 mask 的 `mAP50`、`mAP50-95`、precision、recall 和类别级结果。
- 低照度、反光、浑浊、遮挡和密集鱼群分别统计，不只给一个总平均数。
- 输出掩码坐标与原始帧尺寸一致；没有标定时大小只使用像素或相对单位。
- 报告附固定样例截图或视频关键帧，且不把 smoke 指标写成现场效果。

## 7. 与其它模块的关系

- 各自维护本模块的 `fish_train`（`labels.py` 的类别契约与 `cls` 保持一致，改类别顺序要先协商）；**不要 import 对方模块**。
- 与 `underwater` 的关系：`underwater` 产出的数据集版本可作为分割训练输入，`seg` 只在配置里引用数据路径（`--override data.root=...`），不复制增强代码。
- 需要给框架加分割专用能力（如掩码后处理钩子）时，单独开跨模块 PR，由框架维护者 review。

## 8. 风险与后续

- 公开水下掩码数据的域差异较大，必须在养殖池固定样例上复核。
- 掩码标注成本高，自采数据的分割标签需要单独评估（不设固定标注岗位）。
- 分割与检测双模型串联会增加推理耗时，模型是否拆分由推理服务侧（`model-service`）评估，不在本模块决定。
