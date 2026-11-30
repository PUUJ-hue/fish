"""评估入口：val 或 test，输出统一的 eval JSON。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import _path  # noqa: F401
from _common import add_config_args, resolve

from fish_train.config import ConfigError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="评估 YOLO26 模型")
    add_config_args(parser)
    parser.add_argument("--weights", default=None, help="默认取 runs/<name>/weights/best.pt")
    parser.add_argument("--out", default=None, help="eval JSON 输出路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = resolve(args)
    except ConfigError as error:
        print(f"配置错误：{error}", file=sys.stderr)
        return 2

    weights = Path(args.weights) if args.weights else (
        Path(config.run.output_dir) / config.run.name / "weights" / "best.pt"
    )
    if not weights.is_file():
        print(f"权重不存在：{weights}；用 --weights 指定", file=sys.stderr)
        return 2

    from fish_train.engine.evaluate import evaluate, format_summary

    result = evaluate(config, weights, config.eval.split, args.out)
    print(format_summary(result))
    if args.out:
        print(f"完整结果：{args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
