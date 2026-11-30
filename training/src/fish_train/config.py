"""训练配置：加载、字段校验和快照输出。

一份配置对应一次实验。实验之间只允许一个主要字段不同，差异写进
``docs/model/EXP-*.md``，不要把差异散落在命令行参数里。
"""

from __future__ import annotations

import dataclasses
import types
import typing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import yaml

OPTIMIZERS = frozenset({"sgd", "adamw"})
SCHEDULERS = frozenset({"cosine", "constant"})
GROUP_KEYS = frozenset({"videoId", "pondId", "batchId"})
MODEL_NAMES = frozenset(
    {"fasterrcnn_mobilenet_v3_large_fpn", "fasterrcnn_resnet50_fpn_v2"}
)
SPLIT_FIELDS = {"train": "train_manifest", "val": "val_manifest", "test": "test_manifest"}


class ConfigError(ValueError):
    """配置缺字段、类型不对或多出未知字段。"""


@dataclass
class RunConfig:
    name: str
    output_dir: str = "runs"
    seed: int = 0
    deterministic: bool = True


@dataclass
class DataConfig:
    version: str
    train_manifest: str
    val_manifest: str
    test_manifest: str | None = None
    classes: list[str] = field(default_factory=lambda: ["fish"])
    group_key: str = "videoId"
    root: str = ""


@dataclass
class ModelConfig:
    name: str = "fasterrcnn_mobilenet_v3_large_fpn"
    pretrained: bool = True
    min_size: int = 800
    max_size: int = 1333
    score_threshold: float = 0.05


@dataclass
class TrainConfig:
    epochs: int = 20
    batch_size: int = 2
    learning_rate: float = 0.005
    weight_decay: float = 5e-4
    optimizer: str = "sgd"
    momentum: float = 0.9
    scheduler: str = "cosine"
    warmup_epochs: float = 1.0
    ema: bool = False
    ema_decay: float = 0.999
    grad_clip_norm: float = 5.0
    amp: bool = True
    num_workers: int = 4
    eval_every: int = 1
    save_every: int = 0


@dataclass
class AugmentConfig:
    """增强强度，取值 0~1，0 表示关闭。水下颜色和浑浊增强排在训练策略实验之后。"""

    hflip: float = 0.0
    brightness: float = 0.0
    contrast: float = 0.0
    saturation: float = 0.0
    color_cast: float = 0.0
    haze: float = 0.0


@dataclass
class Config:
    run: RunConfig
    data: DataConfig
    model: ModelConfig = field(default_factory=ModelConfig)
    train: TrainConfig = field(default_factory=TrainConfig)
    augment: AugmentConfig = field(default_factory=AugmentConfig)

    def validate(self) -> None:
        problems: list[str] = []
        if not self.run.name.strip():
            problems.append("run.name 不能为空")
        if self.train.epochs <= 0:
            problems.append("train.epochs 必须大于 0")
        if self.train.batch_size <= 0:
            problems.append("train.batch_size 必须大于 0")
        if self.train.learning_rate <= 0:
            problems.append("train.learning_rate 必须为正数")
        if self.train.weight_decay < 0:
            problems.append("train.weight_decay 不能为负")
        if self.train.optimizer not in OPTIMIZERS:
            problems.append(f"train.optimizer 只能是 {sorted(OPTIMIZERS)}")
        if self.train.scheduler not in SCHEDULERS:
            problems.append(f"train.scheduler 只能是 {sorted(SCHEDULERS)}")
        if not 0.0 < self.train.ema_decay < 1.0:
            problems.append("train.ema_decay 必须在 (0, 1) 之间")
        if self.train.grad_clip_norm < 0:
            problems.append("train.grad_clip_norm 不能为负")
        if not 0 <= self.train.warmup_epochs <= self.train.epochs:
            problems.append("train.warmup_epochs 必须落在 [0, train.epochs] 内")
        if self.train.num_workers < 0:
            problems.append("train.num_workers 不能为负")
        if self.train.eval_every <= 0:
            problems.append("train.eval_every 必须大于 0")
        if self.train.save_every < 0:
            problems.append("train.save_every 不能为负")
        if not self.data.version.strip():
            problems.append("data.version 不能为空")
        if not self.data.classes:
            problems.append("data.classes 至少要有一个类别")
        duplicates = sorted({c for c in self.data.classes if self.data.classes.count(c) > 1})
        if duplicates:
            problems.append(f"data.classes 有重复类别 {duplicates}")
        if any(not c.strip() for c in self.data.classes):
            problems.append("data.classes 不能包含空类别名")
        if self.data.group_key not in GROUP_KEYS:
            problems.append(f"data.group_key 只能是 {sorted(GROUP_KEYS)}")
        if self.model.name not in MODEL_NAMES:
            problems.append(f"model.name 只能是 {sorted(MODEL_NAMES)}")
        if self.model.min_size <= 0:
            problems.append("model.min_size 必须大于 0")
        if self.model.max_size < self.model.min_size:
            problems.append("model.max_size 不能小于 model.min_size")
        if not 0 <= self.model.score_threshold < 1:
            problems.append("model.score_threshold 必须在 [0, 1) 内")
        for name in (f.name for f in dataclasses.fields(AugmentConfig)):
            value = getattr(self.augment, name)
            if not 0 <= value <= 1:
                problems.append(f"augment.{name} 必须在 [0, 1] 内")
        if problems:
            raise ConfigError("配置校验失败：\n- " + "\n- ".join(problems))

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @property
    def image_root(self) -> Path:
        return Path(self.data.root) if self.data.root else Path(".")

    def manifest_file(self, split: str) -> Path:
        if split not in SPLIT_FIELDS:
            raise ConfigError(f"未知数据划分 {split!r}，只能是 {sorted(SPLIT_FIELDS)}")
        value = getattr(self.data, SPLIT_FIELDS[split])
        if not value:
            raise ConfigError(f"data.{SPLIT_FIELDS[split]} 未配置，不能使用 {split} 集")
        path = Path(value)
        if not path.is_absolute() and self.data.root:
            path = Path(self.data.root) / path
        return path


def _build(cls: type, data: Any, where: str) -> Any:
    if not isinstance(data, Mapping):
        raise ConfigError(f"{where}：需要 key: value 结构，实际是 {type(data).__name__}")
    fields = {f.name: f for f in dataclasses.fields(cls)}
    unknown = sorted(set(data) - set(fields))
    if unknown:
        raise ConfigError(f"{where}：未知字段 {unknown}，可用字段 {sorted(fields)}")
    hints = typing.get_type_hints(cls)
    kwargs: dict[str, Any] = {}
    for name, item in fields.items():
        if name in data:
            kwargs[name] = _coerce(data[name], hints[name], f"{where}.{name}")
        elif item.default is dataclasses.MISSING and item.default_factory is dataclasses.MISSING:
            raise ConfigError(f"{where}：缺少必填字段 {name}")
    return cls(**kwargs)


def _coerce(value: Any, tp: Any, where: str) -> Any:
    origin = typing.get_origin(tp)
    if origin is types.UnionType or origin is typing.Union:
        args = typing.get_args(tp)
        inner = [a for a in args if a is not type(None)]
        if value is None:
            if len(inner) == len(args):
                raise ConfigError(f"{where}：不能为 null")
            return None
        if len(inner) != 1:
            raise ConfigError(f"{where}：不支持的联合类型 {tp}")
        return _coerce(value, inner[0], where)
    if origin is list:
        item_types = typing.get_args(tp)
        item_tp = item_types[0] if item_types else Any
        if not isinstance(value, list):
            raise ConfigError(f"{where}：需要列表，实际是 {type(value).__name__}")
        return [_coerce(item, item_tp, f"{where}[{i}]") for i, item in enumerate(value)]
    if tp is bool:
        if not isinstance(value, bool):
            raise ConfigError(f"{where}：需要 true/false，实际是 {value!r}")
        return value
    if tp is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{where}：需要整数，实际是 {value!r}")
        return value
    if tp is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{where}：需要数字，实际是 {value!r}")
        return float(value)
    if tp is str:
        if not isinstance(value, str):
            raise ConfigError(f"{where}：需要字符串，实际是 {value!r}")
        return value
    if dataclasses.is_dataclass(tp):
        return _build(tp, value, where)
    raise ConfigError(f"{where}：不支持的字段类型 {tp}")


def load_config(path: str | Path) -> Config:
    source = Path(path)
    if not source.is_file():
        raise ConfigError(f"配置文件不存在：{source}")
    raw = yaml.safe_load(source.read_text(encoding="utf-8"))
    if raw is None:
        raise ConfigError(f"{source}：配置为空")
    config = _build(Config, raw, "config")
    config.validate()
    return config


def dump_config(config: Config) -> str:
    return yaml.safe_dump(
        config.to_dict(), allow_unicode=True, sort_keys=False, default_flow_style=False
    )
