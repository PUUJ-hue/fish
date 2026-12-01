"""把 RAS-MortDB 原始包转成 Ultralytics 两类检测数据集。"""

from __future__ import annotations

import argparse
import json
import sys

import _path  # noqa: F401

from fish_train.datasets.ras_mortdb import convert_ras_mortdb
from fish_train.labels import CLASSES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RAS-MortDB → YOLO 两类检测数据集")
    parser.add_argument("--source", required=True, help="解压后的包根目录（含 dataset/）")
    parser.add_argument("--out", required=True, help="输出目录，会被写入 images/ labels/ data.yaml")
    parser.add_argument(
        "--link",
        default="auto",
        choices=["auto", "symlink", "hardlink", "copy"],
        help="图像落盘方式，默认 auto（优先符号链接，失败退化复制）",
    )
    args = parser.parse_args(argv)

    report = convert_ras_mortdb(args.source, args.out, link=args.link)
    payload = report.to_dict()
    payload["classNames"] = list(CLASSES)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print(
        "注意：RAS-MortDB 包内没有 data.yaml，0/1 与 Dead/Live 的对应按"
        " labels.RAS_MORTDB_SOURCE_TO_TARGET 映射。训练前必须抽图核对，"
        "映射反了检测指标看起来仍然正常。",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
