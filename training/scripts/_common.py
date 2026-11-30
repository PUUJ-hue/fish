"""脚本共用的命令行参数：配置文件加覆盖参数。

同一份 yaml 是基线，命令行只覆盖本次要改的字段。这样多人分工时，
每个人用同一个框架、不同的 ``--task/--model/--data-root`` 就能跑各自的实验。
"""

from __future__ import annotations

import argparse

from fish_train.config import Config, ConfigError, load_config

# 常用参数的简写；其余字段一律走 --set。
OVERRIDE_PATHS = {
    "task": "task",
    "model": "model.weights",
    "imgsz": "model.imgsz",
    "epochs": "train.epochs",
    "batch": "train.batch",
    "lr0": "train.lr0",
    "optimizer": "train.optimizer",
    "workers": "train.workers",
    "device": "train.device",
    "seed": "run.seed",
    "name": "run.name",
    "output-dir": "run.output_dir",
    "data-root": "data.root",
    "data-yaml": "data.yaml",
    "conf": "eval.conf",
    "iou": "eval.iou",
    "split": "eval.split",
}


def add_config_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument("--config", required=True, help="配置 yaml 路径")
    parser.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="按点号路径覆盖任意字段，可重复，例如 --set train.patience=20",
    )
    for flag, path in OVERRIDE_PATHS.items():
        parser.add_argument(
            f"--{flag}",
            dest=flag.replace("-", "_"),
            default=None,
            metavar="VALUE",
            help=f"等价于 --set {path}=VALUE",
        )
    return parser


def overrides_from_args(args: argparse.Namespace) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for flag, path in OVERRIDE_PATHS.items():
        value = getattr(args, flag.replace("-", "_"), None)
        if value is not None:
            overrides[path] = str(value)
    for item in args.set:
        if "=" not in item:
            raise ConfigError(f"--set 需要 KEY=VALUE，实际是 {item!r}")
        key, value = item.split("=", 1)
        overrides[key.strip()] = value.strip()
    return overrides


def resolve(args: argparse.Namespace) -> Config:
    return load_config(args.config, overrides_from_args(args))
