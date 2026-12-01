"""快速验证：共享内核可导入、配置可解析、模块接口契约一致。

不依赖 pytest/ultralytics，可在无 GPU 的机器上跑。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "framework"))
sys.path.insert(0, str(ROOT))

from fish_train.config import load_config  # noqa: E402
from modules.classification import api as cls_api  # noqa: E402
from modules.segmentation import api as seg_api  # noqa: E402
from modules.underwater import api as uw_api  # noqa: E402

failures: list[str] = []

# 1. 共享内核能解析两类基线与分割基线
detect = load_config(ROOT / "configs" / "exp-001-ras-mortdb.yaml")
if detect.task != "detect" or list(detect.data.classes) != ["live_fish", "dead_fish"]:
    failures.append(f"二分类基线解析异常：task={detect.task} classes={detect.data.classes}")
segment = load_config(ROOT / "configs" / "exp-002-usis10k-seg.yaml")
if segment.task != "segment" or list(segment.data.classes) != ["live_fish"]:
    failures.append(f"分割基线解析异常：task={segment.task} classes={segment.data.classes}")

# 2. 三个模块都实现了统一接口
required = ("MODULE", "TITLE", "OWNER", "TASK", "describe", "load_config", "train", "evaluate", "export")
for module in (cls_api, seg_api, uw_api):
    missing = [name for name in required if not hasattr(module, name)]
    if missing:
        failures.append(f"{module.MODULE} 缺少接口：{missing}")

# 3. 模块代号与目录/主责
expect = {"cls": "姜瀚镇", "seg": "刘浩洋", "underwater": "潘宇恒"}
for module in (cls_api, seg_api, uw_api):
    if expect.get(module.MODULE) != module.OWNER:
        failures.append(f"{module.MODULE} 主责不符：{module.OWNER}")

# 4. 模块的 configs 目录指向自己文件夹
for module in (cls_api, seg_api, uw_api):
    info = module.describe()
    if f"modules\\{ 'classification' if module.MODULE=='cls' else 'segmentation' if module.MODULE=='seg' else 'underwater' }" not in info["configs_dir"]:
        failures.append(f"{module.MODULE} configs_dir 不在自己模块目录：{info['configs_dir']}")

# 5. underwater 是数据模块：describe 标 not_implemented，train 拒绝
if uw_api.describe().get("status") != "not_implemented":
    failures.append("underwater 应标记 not_implemented")
try:
    uw_api.train(None)
    failures.append("underwater.train 应该抛 NotImplementedError")
except NotImplementedError:
    pass

# 6. cls/seg 默认配置可解析
for module in (cls_api, seg_api):
    config = module.load_config()
    if config.task != module.TASK:
        failures.append(f"{module.MODULE} 默认配置 task 不一致：{config.task} != {module.TASK}")

if failures:
    print("FAIL")
    for item in failures:
        print(" -", item)
    raise SystemExit(1)

print("PASS  kernel=ok  modules=cls/seg/underwater  interface=ok  defaults=ok")
print(f"cls  default={cls_api.describe()['default_config']}")
print(f"seg  default={seg_api.describe()['default_config']}")
print(f"underwater status={uw_api.describe()['status']}")
