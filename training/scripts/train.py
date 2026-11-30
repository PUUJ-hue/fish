"""训练入口。"""

from __future__ import annotations

import argparse
import json
import sys

import _path  # noqa: F401  # 把 src 加进 sys.path

from fish_train.config import ConfigError, load_config
from fish_train.data.manifest import dataset_stats, read_manifest, validate_frames
from fish_train.data.split import check_splits


def _check_data(config) -> int:
    split_map = {}
    for split in ("train", "val", "test"):
        if split == "test" and not config.data.test_manifest:
            continue
        frames = read_manifest(config.manifest_file(split))
        errors = validate_frames(frames, config.data.classes)
        if errors:
            print(f"{split} 校验失败（{len(errors)} 条）：")
            for error in errors[:20]:
                print(f"  - {error}")
            return 1
        split_map[split] = frames
    check_splits(split_map, config.data.group_key)
    report = {
        name: dataset_stats(frames, config.data.group_key)
        for name, frames in split_map.items()
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="训练鱼类检测模型")
    parser.add_argument("--config", required=True, help="训练配置 yaml 路径")
    parser.add_argument(
        "--check-data",
        action="store_true",
        help="只校验 manifest 和划分，不训练",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"配置错误：{error}", file=sys.stderr)
        return 2

    if args.check_data:
        return _check_data(config)

    from fish_train.engine.train import train

    train(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
