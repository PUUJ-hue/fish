"""训练入口，支持命令行覆盖配置字段。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import _path  # noqa: F401  # 把 src 加进 sys.path
from _common import add_config_args, resolve

from fish_train.config import ConfigError, dump_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="训练 YOLO26 鱼类检测/分割模型（task 决定检测还是分割）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    add_config_args(parser)
    parser.add_argument("--dry-run", action="store_true", help="只打印解析后的配置，不训练")
    parser.add_argument(
        "--pointer",
        default=None,
        help="把 run 目录写到这个文件，供 sh 脚本读取",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = resolve(args)
    except ConfigError as error:
        print(f"配置错误：{error}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(dump_config(config))
        return 0

    if not config.data.yaml_path.is_file():
        print(
            f"数据集配置不存在：{config.data.yaml_path}\n"
            "先跑 training/scripts/prepare_ras_mortdb.py，或用 --data-root 指向正确的数据集",
            file=sys.stderr,
        )
        return 2

    from fish_train.engine.train import train

    summary = train(config)
    if args.pointer:
        pointer = Path(args.pointer)
        try:
            pointer.parent.mkdir(parents=True, exist_ok=True)
            pointer.write_text(summary["run"] + "\n", encoding="utf-8")
        except OSError as error:
            # 指针文件只是给 sh 脚本省一次解析，写不了也不该让训练结果丢掉。
            print(f"警告：run 指针写入失败（{error}），run 目录见上面的 summary", file=sys.stderr)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
