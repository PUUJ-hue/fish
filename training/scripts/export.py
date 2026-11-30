"""导出入口：把权重转成 ONNX，并写出 sha256 和校验结果。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import _path  # noqa: F401

from fish_train.config import ConfigError, load_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="导出 ONNX 权重")
    parser.add_argument("--config", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--out", help="默认写到权重同目录的 .onnx")
    parser.add_argument("--input-size", type=int, default=None)
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"配置错误：{error}", file=sys.stderr)
        return 2

    import torch

    from fish_train.engine.checkpoint import load_checkpoint
    from fish_train.export.onnx import export_onnx
    from fish_train.models.builder import build_model

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_model(config.model, len(config.data.classes))
    payload = load_checkpoint(args.checkpoint, model)
    model.to(device)

    target = Path(args.out) if args.out else Path(args.checkpoint).with_suffix(".onnx")
    info = export_onnx(
        model,
        target,
        input_size=args.input_size or config.model.min_size,
    )
    info["checkpoint"] = args.checkpoint
    info["checkpointEpoch"] = payload.get("epoch")
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0 if info.get("verified") is not False else 1


if __name__ == "__main__":
    raise SystemExit(main())
