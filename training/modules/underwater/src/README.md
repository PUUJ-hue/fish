# underwater/src（水下数据模块实现）

按维护者要求，**当前只建目录、不写实现**。后续在这里放：

- 数据清洗（损坏图像、空标注、坐标越界、类别顺序）
- 增强算子（颜色/浑浊/反光/折射/低照度/遮挡）
- 数据集版本产出（`data.yaml` + manifest）

接口已在 `../api.py` 声明（`build_dataset_version` 等），全部抛 `NotImplementedError`。
实现后要同步：

1. `../api.py` 里的 `describe()` 状态（`not_implemented` → 可用）
2. `../README.md` 的目录说明
3. `docs/design/modules/underwater-data-processing.md`
