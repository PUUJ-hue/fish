"""训练主流程：读配置 → 校验数据 → 训练 → 定期评估 → 保存权重。

一次 run 一个目录，目录里固定有 ``config.yaml``、``env.json``、
``data-stats.json``、``metrics.jsonl``、``eval/``、``checkpoints/``，
实验记录直接引用这些文件，不另外抄一份数字。
"""

from __future__ import annotations

import json
import math
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import torch
from torch import nn
from torch.utils.data import DataLoader
from tqdm import tqdm

from ..config import Config, dump_config
from ..data.dataset import FrameDataset, collate
from ..data.manifest import dataset_stats, read_manifest, validate_frames
from ..data.split import check_splits
from ..envinfo import collect_env
from ..metrics.detection import format_summary
from ..models.builder import build_model
from ..seed import set_seed, worker_init_fn
from .checkpoint import save_checkpoint
from .ema import ModelEMA
from .evaluate import evaluate_loader


def build_optimizer(model: nn.Module, config: Config) -> torch.optim.Optimizer:
    parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]
    if config.train.optimizer == "sgd":
        return torch.optim.SGD(
            parameters,
            lr=config.train.learning_rate,
            momentum=config.train.momentum,
            weight_decay=config.train.weight_decay,
        )
    return torch.optim.AdamW(
        parameters,
        lr=config.train.learning_rate,
        weight_decay=config.train.weight_decay,
    )


def build_scheduler(
    optimizer: torch.optim.Optimizer, config: Config, steps_per_epoch: int
):
    total_steps = max(1, config.train.epochs * steps_per_epoch)
    warmup_steps = int(config.train.warmup_epochs * steps_per_epoch)
    if config.train.scheduler == "constant" and warmup_steps == 0:
        return None

    def lr_lambda(step: int) -> float:
        if warmup_steps and step < warmup_steps:
            return (step + 1) / warmup_steps
        if config.train.scheduler == "constant":
            return 1.0
        progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
        return 0.5 * (1.0 + math.cos(math.pi * min(1.0, progress)))

    return torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)


def make_scaler(enabled: bool) -> Any:
    if not enabled:
        return None
    try:
        return torch.amp.GradScaler("cuda", enabled=True)
    except (AttributeError, TypeError):
        return torch.cuda.amp.GradScaler(enabled=True)


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    scheduler: Any,
    scaler: Any,
    device: torch.device,
    epoch: int,
    config: Config,
    ema: ModelEMA | None = None,
) -> dict[str, float]:
    model.train()
    totals: dict[str, float] = {}
    progress = tqdm(
        loader,
        desc=f"epoch {epoch + 1}/{config.train.epochs}",
        leave=False,
        dynamic_ncols=True,
    )
    for images, targets in progress:
        images = [image.to(device) for image in images]
        targets = [
            {
                key: value.to(device) if torch.is_tensor(value) else value
                for key, value in target.items()
            }
            for target in targets
        ]
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type=device.type, enabled=scaler is not None):
            losses = model(images, targets)
            loss = sum(losses.values())
        if not torch.isfinite(loss):
            raise RuntimeError(
                f"epoch {epoch + 1} 出现非有限损失："
                + json.dumps({key: float(value) for key, value in losses.items()})
            )
        trainable = [p for p in model.parameters() if p.requires_grad]
        if scaler is not None:
            scaler.scale(loss).backward()
            if config.train.grad_clip_norm:
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(trainable, config.train.grad_clip_norm)
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            if config.train.grad_clip_norm:
                torch.nn.utils.clip_grad_norm_(trainable, config.train.grad_clip_norm)
            optimizer.step()
        if scheduler is not None:
            scheduler.step()
        if ema is not None:
            ema.update(model)
        for key, value in losses.items():
            totals[key] = totals.get(key, 0.0) + float(value.detach())
        progress.set_postfix(loss=f"{float(loss.detach()):.4f}")
    progress.close()
    steps = max(1, len(loader))
    return {key: value / steps for key, value in totals.items()}


def _load_split(config: Config, split: str) -> list[dict[str, Any]]:
    frames = read_manifest(config.manifest_file(split))
    errors = validate_frames(frames, config.data.classes)
    if errors:
        raise ValueError(f"{split} manifest 校验失败：\n- " + "\n- ".join(errors[:20]))
    return frames


def train(config: Config) -> Path:
    set_seed(config.run.seed, config.run.deterministic)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = Path(config.run.output_dir) / f"{config.run.name}-{stamp}"
    for name in ("checkpoints", "eval"):
        (run_dir / name).mkdir(parents=True, exist_ok=True)
    (run_dir / "config.yaml").write_text(dump_config(config), encoding="utf-8")

    env = collect_env()
    (run_dir / "env.json").write_text(
        json.dumps(env, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    split_map: dict[str, list[dict[str, Any]]] = {}
    for split in ("train", "val"):
        split_map[split] = _load_split(config, split)
    if config.data.test_manifest:
        split_map["test"] = _load_split(config, "test")
    check_splits(split_map, config.data.group_key)
    stats = {
        name: dataset_stats(frames, config.data.group_key)
        for name, frames in split_map.items()
    }
    (run_dir / "data-stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    train_dataset = FrameDataset(
        split_map["train"], config.image_root, config.data.classes, config.augment
    )
    val_dataset = FrameDataset(
        split_map["val"], config.image_root, config.data.classes
    )
    train_loader = DataLoader(
        train_dataset,
        batch_size=config.train.batch_size,
        shuffle=True,
        num_workers=config.train.num_workers,
        collate_fn=collate,
        pin_memory=device.type == "cuda",
        worker_init_fn=worker_init_fn,
        drop_last=len(train_dataset) > config.train.batch_size,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=1,
        shuffle=False,
        num_workers=config.train.num_workers,
        collate_fn=collate,
        pin_memory=device.type == "cuda",
    )

    model = build_model(config.model, len(config.data.classes)).to(device)
    optimizer = build_optimizer(model, config)
    scheduler = build_scheduler(optimizer, config, max(1, len(train_loader)))
    scaler = make_scaler(config.train.amp and device.type == "cuda")
    ema = ModelEMA(model, config.train.ema_decay) if config.train.ema else None

    metrics_path = run_dir / "metrics.jsonl"
    best: dict[str, Any] = {"epoch": 0, "map50": None, "path": None, "sha256": None}
    history: list[dict[str, Any]] = []
    for epoch in range(config.train.epochs):
        started = time.time()
        losses = train_one_epoch(
            model, train_loader, optimizer, scheduler, scaler, device, epoch, config, ema
        )
        record: dict[str, Any] = {
            "epoch": epoch + 1,
            "seconds": round(time.time() - started, 1),
            "lr": optimizer.param_groups[0]["lr"],
            **{f"loss/{key}": round(value, 5) for key, value in losses.items()},
        }
        if len(val_dataset) and (epoch + 1) % config.train.eval_every == 0:
            eval_model = ema.module if ema is not None else model
            result = evaluate_loader(
                eval_model,
                val_loader,
                config.data.classes,
                device,
                config.model.score_threshold,
            )
            (run_dir / "eval" / f"val-epoch{epoch + 1:03d}.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            map50 = result["map"].get("map@0.50")
            record["val/map50"] = map50
            record["val/map75"] = result["map"].get("map@0.75")
            print(f"  val: {format_summary(result)}")
            if map50 is not None and (best["map50"] is None or map50 > best["map50"]):
                saved = save_checkpoint(
                    run_dir / "checkpoints" / "best.pt",
                    eval_model,
                    optimizer,
                    epoch + 1,
                    config.to_dict(),
                    env,
                    {"val": result["map"]},
                )
                best.update(
                    epoch=epoch + 1,
                    map50=map50,
                    path=saved["path"],
                    sha256=saved["sha256"],
                )
        if config.train.save_every and (epoch + 1) % config.train.save_every == 0:
            save_checkpoint(
                run_dir / "checkpoints" / f"epoch-{epoch + 1:03d}.pt",
                ema.module if ema is not None else model,
                optimizer,
                epoch + 1,
                config.to_dict(),
                env,
                None,
            )
        history.append(record)
        with metrics_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(
            f"epoch {epoch + 1}/{config.train.epochs} "
            + " ".join(f"{key}={value:.4f}" for key, value in losses.items())
            + (f" val/map50={record['val/map50']}" if "val/map50" in record else "")
        )

    last = save_checkpoint(
        run_dir / "checkpoints" / "last.pt",
        ema.module if ema is not None else model,
        optimizer,
        config.train.epochs,
        config.to_dict(),
        env,
        {"val": {"map50": best["map50"]}},
    )
    summary = {
        "run": str(run_dir),
        "best": best,
        "last": last,
        "epochs": config.train.epochs,
        "datasetVersion": config.data.version,
        "gitCommit": env.get("gitCommit"),
        "history": history,
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"run 目录：{run_dir}")
    if best["path"]:
        print(f"best：{best['path']} sha256={best['sha256']}")
    return run_dir
