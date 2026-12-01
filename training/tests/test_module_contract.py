"""模块接口契约自检。

既能在装了 pytest 的环境里跑（``python -m pytest training/tests``），
也能在没有 pytest 的机器上直接执行：

    python training/tests/test_module_contract.py

检查四件事：内核可导入并解析基线配置、三个模块实现统一接口、主责与模块代号一致、
``underwater`` 作为数据模块正确拒绝训练动作。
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

REQUIRED_API = ("MODULE", "TITLE", "OWNER", "TASK", "describe", "load_config", "train", "evaluate", "export")
MODULES = (cls_api, seg_api, uw_api)
EXPECTED_OWNER = {"cls": "姜瀚镇", "seg": "刘浩洋", "underwater": "潘宇恒"}
EXPECTED_DIR = {"cls": "classification", "seg": "segmentation", "underwater": "underwater"}


def check_kernel_baselines() -> list[str]:
    problems: list[str] = []
    detect = load_config(ROOT / "configs" / "exp-001-ras-mortdb.yaml")
    if detect.task != "detect" or list(detect.data.classes) != ["live_fish", "dead_fish"]:
        problems.append(f"二分类基线解析异常：task={detect.task} classes={detect.data.classes}")
    segment = load_config(ROOT / "configs" / "exp-002-usis10k-seg.yaml")
    if segment.task != "segment" or list(segment.data.classes) != ["live_fish"]:
        problems.append(f"分割基线解析异常：task={segment.task} classes={segment.data.classes}")
    return problems


def check_module_interfaces() -> list[str]:
    problems: list[str] = []
    for module in MODULES:
        missing = [name for name in REQUIRED_API if not hasattr(module, name)]
        if missing:
            problems.append(f"{module.MODULE} 缺少接口：{missing}")
            continue
        if EXPECTED_OWNER.get(module.MODULE) != module.OWNER:
            problems.append(f"{module.MODULE} 主责不符：{module.OWNER}")
        configs_dir = module.describe().get("configs_dir", "")
        if f"modules\\{EXPECTED_DIR[module.MODULE]}" not in configs_dir:
            problems.append(f"{module.MODULE} configs_dir 不在自己模块目录：{configs_dir}")
    return problems


def check_default_configs() -> list[str]:
    problems: list[str] = []
    for module in (cls_api, seg_api):
        config = module.load_config()
        if config.task != module.TASK:
            problems.append(f"{module.MODULE} 默认配置 task 不一致：{config.task} != {module.TASK}")
    return problems


def check_underwater_is_data_only() -> list[str]:
    problems: list[str] = []
    if uw_api.describe().get("status") != "not_implemented":
        problems.append("underwater 应标记 not_implemented")
    try:
        uw_api.train(None)
        problems.append("underwater.train 应该抛 NotImplementedError")
    except NotImplementedError:
        pass
    return problems


def run_all() -> list[str]:
    return (
        check_kernel_baselines()
        + check_module_interfaces()
        + check_default_configs()
        + check_underwater_is_data_only()
    )


# ---- pytest 入口（没有 pytest 时这些函数不会被调用） ----
def test_kernel_baselines() -> None:
    assert check_kernel_baselines() == []


def test_module_interfaces() -> None:
    assert check_module_interfaces() == []


def test_default_configs() -> None:
    assert check_default_configs() == []


def test_underwater_is_data_only() -> None:
    assert check_underwater_is_data_only() == []


def main() -> int:
    problems = run_all()
    if problems:
        print("FAIL")
        for item in problems:
            print(" -", item)
        return 1
    print("PASS  kernel=ok  modules=cls/seg/underwater  interface=ok  defaults=ok")
    print(f"cls  default={cls_api.describe()['default_config']}")
    print(f"seg  default={seg_api.describe()['default_config']}")
    print(f"underwater status={uw_api.describe()['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
