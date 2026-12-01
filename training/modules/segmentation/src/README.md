# segmentation/src（分割模块自有实现）

放**分割专属**的代码，例如：

- 掩码质量检查（大小、孔洞、边界）
- 掩码后处理（连通域、平滑、与框的一致性）
- 类别级 box/mask 指标汇总

不放通用训练逻辑：配置、训练/评估/导出循环由二分类模块的框架包
`training/modules/classification/fish_train` 提供（只读复用，seg → cls 单向依赖）。

新增文件时同步更新 `modules/segmentation/README.md` 的目录说明。
