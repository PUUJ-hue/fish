#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""训练入口。配置见 training/configs/*.yaml。

除了跑训练，它还负责把「这次到底用的什么环境、什么数据、什么权重」落到文件里，
否则两周后没人能复现（这也是实验记录模板要求 Git commit / GPU / 环境的原因）。
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import time

import yaml


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def env_info():
    import torch
    import ultralytics
    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "ultralytics": ultralytics.__version__,
        "cuda_available": torch.cuda.is_available(),
        "cuda_version": torch.version.cuda,
    }
    if torch.cuda.is_available():
        info["gpu"] = torch.cuda.get_device_name(0)
        info["gpu_mem_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 1024 ** 3, 1)
    return info


def dataset_info(data_yaml):
    with open(data_yaml, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    root = d.get("path") or os.path.dirname(os.path.abspath(data_yaml))
    out = {"data_yaml": os.path.abspath(data_yaml), "names": d.get("names"), "root": root}
    for split in ("train", "val", "test"):
        p = os.path.join(root, d.get(split, "images/" + split))
        n = len([x for x in os.listdir(p)]) if os.path.isdir(p) else 0
        out[split + "_images"] = n
    man = os.path.join(root, "split_manifest.json")
    if os.path.exists(man):
        m = json.load(open(man, encoding="utf-8"))
        out["split_manifest_sha256"] = sha256(man)
        out["class_boxes"] = m.get("class_boxes")
        out["seed_of_split"] = m.get("seed")
        out["ratios"] = m.get("ratios")
        out["groups"] = len(m.get("groups", {}))
    return out


def last_row(csv_path):
    if not os.path.exists(csv_path):
        return {}
    lines = [x.strip() for x in open(csv_path, encoding="utf-8").read().strip().splitlines()]
    if len(lines) < 2:
        return {}
    head = [h.strip() for h in lines[0].split(",")]
    val = [v.strip() for v in lines[-1].split(",")]
    row = {}
    for k, v in zip(head, val):
        try:
            row[k] = float(v)
        except ValueError:
            row[k] = v
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--model", default=None, help="覆盖配置里的权重路径（离线时指向本地 .pt）")
    ap.add_argument("--device", default=None)
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--project", default=None)
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for k in ("model", "device", "epochs", "name", "project"):
        v = getattr(args, k)
        if v is not None:
            cfg[k] = v

    # project 用绝对路径：ultralytics 会把相对的 project 挂到它自己的 runs_dir 下面，
    # 导致产物跑到 runs/detect/... 里，和配置里写的路径对不上。
    cfg["project"] = os.path.abspath(cfg["project"])

    data = cfg["data"]
    if not os.path.exists(data):
        sys.exit("数据配置不存在：%s\n先跑 training/src/dataset.py" % data)

    from ultralytics import YOLO

    env = env_info()
    ds = dataset_info(data)
    model_path = cfg["model"]
    model_sha = sha256(model_path) if os.path.exists(str(model_path)) else None
    print("环境：", json.dumps(env, ensure_ascii=False))
    print("数据：", json.dumps(ds, ensure_ascii=False))
    print("权重：", model_path, "| sha256:", model_sha)

    model = YOLO(model_path)
    t0 = time.time()
    model.train(
        data=data,
        epochs=cfg["epochs"],
        imgsz=cfg["imgsz"],
        batch=cfg["batch"],
        seed=cfg["seed"],
        device=cfg["device"],
        workers=cfg["workers"],
        patience=cfg["patience"],
        optimizer=cfg["optimizer"],
        lr0=cfg["lr0"],
        weight_decay=cfg["weight_decay"],
        deterministic=cfg["deterministic"],
        amp=cfg["amp"],
        cos_lr=cfg.get("cos_lr", False),
        project=cfg["project"],
        name=cfg["name"],
        exist_ok=True,
        plots=True,
        val=True,
        verbose=True,
    )
    dur = time.time() - t0
    run_dir = str(model.trainer.save_dir)

    best = os.path.join(run_dir, "weights", "best.pt")
    info = {
        "exp_id": cfg["exp_id"],
        "config": os.path.abspath(args.config),
        "config_sha256": sha256(args.config),
        "model_path": str(model_path),
        "model_sha256": model_sha,
        "env": env,
        "dataset": ds,
        "run_dir": run_dir,
        "train_seconds": round(dur, 1),
        "epochs": cfg["epochs"],
        "img_size": cfg["imgsz"],
        "batch": cfg["batch"],
        "seed": cfg["seed"],
        "final_metrics": last_row(os.path.join(run_dir, "results.csv")),
        "weights_best": best if os.path.exists(best) else None,
        "weights_best_sha256": sha256(best) if os.path.exists(best) else None,
        "weights_last_sha256": sha256(os.path.join(run_dir, "weights", "last.pt"))
        if os.path.exists(os.path.join(run_dir, "weights", "last.pt")) else None,
    }
    shutil.copy2(args.config, os.path.join(run_dir, os.path.basename(args.config)))
    with open(os.path.join(run_dir, "train_info.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print("\n训练完成，用时 %.1f s" % dur)
    print("权重：", best)
    print("train_info.json 已写入 run 目录")
    if info["final_metrics"]:
        m = info["final_metrics"]
        keys = [k for k in m if ("mAP" in k or "precision" in k or "recall" in k)]
        print("末轮指标：", {k: round(m[k], 4) for k in keys if isinstance(m[k], float)})


if __name__ == "__main__":
    main()
