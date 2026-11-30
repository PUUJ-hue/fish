#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""原始数据集 → YOLO 目录（含按组划分、防泄漏）。

支持两种常见原始格式：

1. YOLO 平铺：`images/*.jpg` 旁边有同名 `*.txt`，可带 `classes.txt`；
2. COCO：一个 `*.json` 含 `images` / `annotations` / `categories`。

划分按**组**做（默认取图片所在目录名），整组只进一个划分，避免同一段视频的相邻帧
同时落进训练集和测试集。

用法：
    python training/src/dataset.py --raw D:/fish_data/ras-mortdb/raw --out D:/fish_data/ras-mortdb/yolo
"""
import argparse
import hashlib
import json
import os
import random
import shutil
import sys
from collections import Counter, defaultdict

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def find_images(root):
    out = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if os.path.splitext(f)[1].lower() in IMG_EXT:
                out.append(os.path.join(dp, f))
    return sorted(out)


def find_coco(root):
    cands = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if not f.lower().endswith(".json"):
                continue
            p = os.path.join(dp, f)
            try:
                with open(p, encoding="utf-8") as fh:
                    head = fh.read(4096)
                if '"annotations"' in head and '"images"' in head and '"categories"' in head:
                    cands.append(p)
            except (OSError, UnicodeDecodeError):
                continue
    return cands


def load_coco(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    names = [c["name"] for c in sorted(d["categories"], key=lambda c: c["id"])]
    id2idx = {c["id"]: i for i, c in enumerate(sorted(d["categories"], key=lambda c: c["id"]))}
    by_img = defaultdict(list)
    for a in d["annotations"]:
        x, y, w, h = a["bbox"]  # COCO: 左上角 + 宽高，绝对像素
        by_img[a["image_id"]].append((id2idx[a["category_id"]], x, y, w, h))
    imgs = {i["id"]: i for i in d["images"]}
    return names, by_img, imgs


def to_yolo_line(cls, x, y, w, h, iw, ih):
    cx, cy = (x + w / 2) / iw, (y + h / 2) / ih
    bw, bh = w / iw, h / ih
    if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < bw <= 1 and 0 < bh <= 1):
        return None
    return "%d %.6f %.6f %.6f %.6f" % (cls, cx, cy, bw, bh)


def label_path_for(img_path, raw_root):
    """YOLO 约定：`images/x.jpg` 对应 `labels/x.txt`；平铺时同目录同名。"""
    beside = os.path.splitext(img_path)[0] + ".txt"
    if os.path.exists(beside):
        return beside
    parts = os.path.normpath(img_path).split(os.sep)
    if "images" in parts:
        i = len(parts) - 1 - parts[::-1].index("images")
        cand = os.sep.join(parts[:i] + ["labels"] + parts[i + 1:])
        cand = os.path.splitext(cand)[0] + ".txt"
        if os.path.exists(cand):
            return cand
    return None


def infer_group(path, raw_root, group_regex):
    rel = os.path.relpath(path, raw_root)
    if group_regex:
        import re
        m = re.search(group_regex, os.path.basename(path))
        if m:
            # 有捕获组就把各组拼起来（例如 (桶号)_(日期)），否则用整段匹配
            if m.groups():
                return "_".join(g for g in m.groups() if g)
            return m.group(0)
    d = os.path.dirname(rel)
    return d if d not in ("", ".") else "root"


def split_groups(groups, ratios, seed):
    """按组分配划分。

    不能简单地「累积到 train 配额就换下一个」——组少的时候会全被 train 吃掉。
    这里每次把当前组放进「距离目标最远的那个划分」（按目标归一化比较缺口），
    这样即使只有三四个组，val/test 也不会是空的。
    """
    names = sorted(groups)
    rng = random.Random(seed)
    rng.shuffle(names)
    total = sum(len(groups[g]) for g in names)
    keys = ("train", "val", "test")
    targets = {k: max(total * r, 1e-9) for k, r in zip(keys, ratios)}
    cur = {k: 0 for k in keys}
    assign = {}
    for g in names:
        k = max(keys, key=lambda s: (targets[s] - cur[s]) / targets[s])
        assign[g] = k
        cur[k] += len(groups[g])
    return assign


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, help="原始数据集根目录")
    ap.add_argument("--out", required=True, help="输出 YOLO 目录")
    ap.add_argument("--ratios", default="0.7,0.15,0.15")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--group-regex", default=None, help="从文件名提取组键的正则")
    ap.add_argument("--names", default=None, help="逗号分隔的类别名（passthrough 模式必填）")
    ap.add_argument("--mode", default="auto", choices=["auto", "yolo", "coco", "passthrough"])
    args = ap.parse_args()

    if args.mode == "passthrough":
        # 数据集自带 train/valid/test，不重划分、不复制，只写一份 data.yaml
        raw = os.path.abspath(args.raw)
        names = [x.strip() for x in (args.names or "").split(",") if x.strip()]
        if not names:
            ct = os.path.join(raw, "classes.txt")
            if os.path.exists(ct):
                names = [x.strip() for x in open(ct, encoding="utf-8") if x.strip()]
        if not names:
            sys.exit("passthrough 模式需要 --names 或 raw/classes.txt")
        val_dir = "valid" if os.path.isdir(os.path.join(raw, "valid", "images")) else "val"
        out = os.path.abspath(args.out)
        os.makedirs(out, exist_ok=True)
        data_yaml = os.path.join(out, "data.yaml")
        with open(data_yaml, "w", encoding="utf-8", newline="\n") as f:
            f.write("# passthrough：沿用数据集自带的划分，未重划分\n")
            f.write("path: %s\n" % raw.replace("\\", "/"))
            f.write("train: train/images\nval: %s/images\ntest: test/images\n" % val_dir)
            f.write("nc: %d\nnames: %s\n" % (len(names), json.dumps(names, ensure_ascii=False)))
        print("已生成：", data_yaml)
        print("类别：", names)
        for s in ("train", val_dir, "test"):
            p = os.path.join(raw, s, "images")
            print("  %-5s %d 张" % (s, len(os.listdir(p)) if os.path.isdir(p) else 0))
        print("注意：这是数据集**自带**的划分，是否按组防泄漏需要单独核查（见官方划分核查脚本）")
        return

    ratios = [float(x) for x in args.ratios.split(",")]
    assert abs(sum(ratios) - 1) < 1e-6, "三个比例之和必须为 1"

    raw = os.path.abspath(args.raw)
    out = os.path.abspath(args.out)
    images = find_images(raw)
    if not images:
        sys.exit("没找到图片，检查 --raw 路径")

    coco = find_coco(raw) if args.mode in ("auto", "coco") else []
    use_coco = bool(coco) and args.mode != "yolo"
    names = None
    label_of = {}   # image path -> list of yolo lines

    if use_coco:
        print("检测到 COCO 标注：", ", ".join(os.path.basename(c) for c in coco))
        for p in coco:
            n, by_img, imgs = load_coco(p)
            names = names or n
            base = os.path.dirname(p)
            for iid, meta in imgs.items():
                fp = meta.get("file_name", "")
                cand = os.path.join(base, fp)
                if not os.path.exists(cand):
                    cand = os.path.join(raw, fp)
                if not os.path.exists(cand):
                    continue
                lines = []
                for cls, x, y, w, h in by_img.get(iid, []):
                    ln = to_yolo_line(cls, x, y, w, h, meta["width"], meta["height"])
                    if ln:
                        lines.append(ln)
                label_of[cand] = lines
        images = [p for p in images if p in label_of]
    else:
        print("按 YOLO 平铺格式处理")
        if args.names:
            names = [x.strip() for x in args.names.split(",") if x.strip()]
        cls_txt = os.path.join(raw, "classes.txt")
        if names is None and os.path.exists(cls_txt):
            names = [x.strip() for x in open(cls_txt, encoding="utf-8") if x.strip()]
        for p in images:
            lp = label_path_for(p, raw)
            lines = []
            if lp:
                lines = [x.strip() for x in open(lp, encoding="utf-8") if x.strip()]
            label_of[p] = lines
        if names is None:
            ids = {int(l.split()[0]) for ls in label_of.values() for l in ls if l.split()}
            names = ["class_%d" % i for i in range(max(ids) + 1)] if ids else ["fish"]

    if not images:
        sys.exit("没有可用样本（图片与标注没对上）")

    groups = defaultdict(list)
    for p in images:
        groups[infer_group(p, raw, args.group_regex)].append(p)
    assign = split_groups(groups, ratios, args.seed)

    # 统计每个类别、每个划分的框数
    cls_count = Counter()
    for p in images:
        for l in label_of[p]:
            cls_count[int(l.split()[0])] += 1

    if os.path.isdir(out):
        shutil.rmtree(out)
    for s in ("train", "val", "test"):
        os.makedirs(os.path.join(out, "images", s), exist_ok=True)
        os.makedirs(os.path.join(out, "labels", s), exist_ok=True)

    stat = defaultdict(lambda: {"images": 0, "boxes": 0, "groups": 0})
    manifest = {"raw": raw, "seed": args.seed, "ratios": ratios,
                "group_regex": args.group_regex, "classes": names, "groups": {}}
    for g, ps in sorted(groups.items()):
        s = assign[g]
        stat[s]["groups"] += 1
        manifest["groups"][g] = {"split": s, "images": len(ps)}
        for p in ps:
            stem = os.path.splitext(os.path.basename(p))[0]
            # 同名不同目录时加目录前缀，避免覆盖
            if os.path.exists(os.path.join(out, "images", s, stem + os.path.splitext(p)[1])):
                stem = os.path.dirname(os.path.relpath(p, raw)).replace(os.sep, "_") + "_" + stem
            shutil.copy2(p, os.path.join(out, "images", s, stem + os.path.splitext(p)[1]))
            with open(os.path.join(out, "labels", s, stem + ".txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(label_of[p]))
            stat[s]["images"] += 1
            stat[s]["boxes"] += len(label_of[p])

    data_yaml = os.path.join(out, "data.yaml")
    with open(data_yaml, "w", encoding="utf-8", newline="\n") as f:
        f.write("# 由 training/src/dataset.py 生成，勿手改\n")
        f.write("path: %s\n" % out.replace("\\", "/"))
        f.write("train: images/train\nval: images/val\ntest: images/test\n")
        f.write("nc: %d\nnames: %s\n" % (len(names), json.dumps(names, ensure_ascii=False)))

    manifest["split_stats"] = dict(stat)
    manifest["class_boxes"] = {names[i]: c for i, c in sorted(cls_count.items())}
    with open(os.path.join(out, "split_manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("\n类别：", names)
    print("框数分布：", dict(manifest["class_boxes"]))
    print("%-6s %8s %8s %8s %7s" % ("split", "groups", "images", "boxes", "share"))
    for s in ("train", "val", "test"):
        d = stat[s]
        print("%-6s %8d %8d %8d %6.1f%%" % (s, d["groups"], d["images"], d["boxes"],
                                            d["images"] / len(images) * 100))
    print("\n输出：", out)
    print("说明：划分按组进行，同组图片不会跨划分（防泄漏）")


if __name__ == "__main__":
    main()
