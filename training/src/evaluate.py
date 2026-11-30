#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在指定划分上评估 best.pt，导出 metrics.json。

只用 `test` 划分出结论；`val` 是训练时用来挑 checkpoint 的，不能拿来报最终指标——
拿 val 报指标等于用调参用的数据自评，数字会虚高。
"""
import argparse
import json
import os
import sys
import time

import yaml


def split_size(data_yaml, split):
    """直接从 data.yaml 指向的目录数图片，不猜 ultralytics 内部属性。"""
    d = yaml.safe_load(open(data_yaml, encoding="utf-8"))
    root = d.get("path") or os.path.dirname(os.path.abspath(data_yaml))
    p = d.get(split) or ("images/" + split)
    p = p if os.path.isabs(p) else os.path.join(root, p)
    if not os.path.isdir(p):
        return None
    return len([f for f in os.listdir(p)
                if os.path.splitext(f)[1].lower() in
                {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--split", default=None)
    ap.add_argument("--weights", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    run_dir = os.path.join(cfg["project"], cfg["name"])
    # 优先级：命令行 --weights > 本次训练产出的 best.pt > 配置里的 model
    # （不能反过来：配置里的 model 是**预训练起点**，不是训练结果，拿它评估会得到接近 0 的 mAP）
    best = os.path.join(run_dir, "weights", "best.pt")
    cfg_w = str(cfg.get("model", ""))
    if args.weights:
        weights = args.weights
    elif os.path.exists(best):
        weights = best
    elif cfg_w.endswith(".pt") and os.path.exists(cfg_w):
        weights = cfg_w
        print("警告：没有找到 %s，退回到配置里的 model（预训练权重），指标不代表训练结果" % best)
    else:
        sys.exit("找不到权重：%s" % best)
    if not os.path.exists(weights):
        sys.exit("找不到权重：%s" % weights)
    split = args.split or cfg["eval_split"]

    from ultralytics import YOLO
    model = YOLO(weights)
    t0 = time.time()
    m = model.val(data=cfg["data"], split=split, imgsz=cfg["imgsz"], batch=cfg["batch"],
                  conf=cfg["eval_conf"], iou=cfg["eval_iou"],
                  project=cfg["project"], name=cfg["name"] + "-eval-" + split,
                  exist_ok=True, plots=True, verbose=False)
    dur = time.time() - t0

    names = m.names if isinstance(m.names, dict) else dict(enumerate(m.names))
    ai = list(getattr(m.box, "ap_class_index", []))
    maps = list(getattr(m.box, "maps", []))
    per_class = {}
    for k, ci in enumerate(ai):
        per_class[str(names.get(int(ci), ci))] = round(float(maps[k]), 4)

    out = {
        "exp_id": cfg["exp_id"],
        "split": split,
        "weights": os.path.abspath(weights),
        "eval_seconds": round(dur, 1),
        "conf": cfg["eval_conf"],
        "iou": cfg["eval_iou"],
        "imgsz": cfg["imgsz"],
        "images": split_size(cfg["data"], split),
        "map50_95": round(float(m.box.map), 4),
        "map50": round(float(m.box.map50), 4),
        "map75": round(float(m.box.map75), 4),
        "precision": round(float(m.box.mp), 4),
        "recall": round(float(m.box.mr), 4),
        "per_class_map50_95": per_class,
        "speed_ms_per_image": {k: round(float(v), 3) for k, v in (m.speed or {}).items()},
    }
    dst = args.out or os.path.join(run_dir, "metrics-%s.json" % split)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("\n写入：", dst)


if __name__ == "__main__":
    main()
