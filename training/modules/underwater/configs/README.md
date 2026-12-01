# underwater/configs（水下数据模块配置）

放数据版本参数，例如：

```yaml
# data-NNN-<短名>.yaml
source: /root/autodl-tmp/fish/data/ras-mortdb
output: /root/autodl-tmp/fish/data/ras-mortdb-aug-v1
seed: 0
augment:
  color_jitter: 0.2
  turbidity: 0.15
```

约定：一个数据版本一个文件，不原地覆盖已有版本；版本登记写进
`docs/datasets/dataset-registry.md`（只追加）。

当前模块只有接口声明，尚未实现（见 `../api.py`）。
