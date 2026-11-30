"""评估入口：校验数据、或用指定权重在 val/test 上评估。"""

from __future__ import annotations

import argparse
import json
import sys

import _path  # noqa: F401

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
    print(json.dumps(
        {
            name: dataset_stats(frames, config.data.group_key)
            for name, frames in split_map.items()
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="评估鱼类检测模型")
    parser.add_argument("--config", required=True)
    parser.add_argument("--checkpoint", help="权重路径，评估时必填")
    parser.add_argument("--split", default="val", choices=["val", "test"])
    parser.add_argument("--out", help="结果 JSON 输出路径")
    parser.add_argument("--check-data", action="store_true", help="只做数据校验")
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"配置错误：{error}", file=sys.stderr)
        return 2

    if args.check_data:
        return _check_data(config)
    if not args.checkpoint:
        parser.error("评估需要 --checkpoint，或用 --check-data 只校验数据")

    from fish_train.engine.evaluate import evaluate_checkpoint
    from fish_train.metrics.detection import format_summary

    result = evaluate_checkpoint(config, args.checkpoint, args.split, args.out)
    print(format_summary(result))
    if args.out:
        print(f"完整结果：{args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
