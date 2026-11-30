"""导出入口：ONNX + 哈希。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import _path  # noqa: F401
from _common import add_config_args, resolve

from fish_train.config import ConfigError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="导出 ONNX 权重")
    add_config_args(parser)
    parser.add_argument("--weights", default=None, help="默认取 runs/<name>/weights/best.pt")
    parser.add_argument("--out", default=None)
    parser.add_argument("--opset", type=int, default=17)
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

    from fish_train.engine.export import export_onnx

    info = export_onnx(weights, args.out, imgsz=config.model.imgsz, opset=args.opset)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
