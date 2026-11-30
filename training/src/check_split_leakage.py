#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""核查一个数据集自带划分是否存在「同组跨划分」泄漏。

为什么需要：检测数据集的图片往往来自连续视频帧，相邻帧几乎一样。如果按图片随机划分，
几乎每张测试图都能在训练集里找到「双胞胎」，mAP 会明显虚高，而这个虚高不会报错、
不会告警，只会让你以为模型很强。

用法：
    python training/src/check_split_leakage.py --data D:/fish_data/ras-mortdb/yolo-official/data.yaml \
        --group-regex "(tl_\\d+)_\\d+_(\\d{8})"
"""
import argparse
import collections
import json
import os
import re
import sys

import yaml

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="data.yaml（需含 path/train/val/test）")
    ap.add_argument("--group-regex", required=True, help="从文件名提取组键的正则，可用捕获组")
    ap.add_argument("--out", default=None, help="结果 JSON 路径")
    args = ap.parse_args()

    d = yaml.safe_load(open(args.data, encoding="utf-8"))
    root = d.get("path") or os.path.dirname(os.path.abspath(args.data))
    pat = re.compile(args.group_regex)

    def group_of(fn):
        m = pat.search(fn)
        if not m:
            return None
        if m.groups():
            return "_".join(g for g in m.groups() if g)
        return m.group(0)

    stats = {}
    for split in ("train", "val", "test"):
        rel = d.get(split)
        if not rel:
            continue
        p = rel if os.path.isabs(rel) else os.path.join(root, rel)
        if not os.path.isdir(p):
            continue
        files = [f for f in os.listdir(p) if os.path.splitext(f)[1].lower() in IMG_EXT]
        cnt = collections.Counter(group_of(f) for f in files)
        stats[split] = {"images": len(files), "groups": cnt,
                        "no_match": cnt.get(None, 0)}

    if not stats:
        sys.exit("没读到任何划分目录，检查 data.yaml 的 path/train/val/test")

    print("%-6s %8s %8s %10s" % ("split", "images", "groups", "no_match"))
    for s, v in stats.items():
        print("%-6s %8d %8d %10d" % (s, v["images"], len(v["groups"]), v["no_match"]))

    result = {"data": os.path.abspath(args.data), "group_regex": args.group_regex, "splits": {}}
    print("")
    for a, b in (("train", "test"), ("train", "val"), ("val", "test")):
        if a not in stats or b not in stats:
            continue
        ga = stats[a]["groups"]
        gb = stats[b]["groups"]
        inter = set(ga) & set(gb)
        leaked_imgs = sum(gb[k] for k in inter if k is not None)
        total_b = stats[b]["images"]
        rate = leaked_imgs / total_b * 100 if total_b else 0
        print("%s ∩ %s：%d 个组重叠 → %s 中 %d/%d 张图（%.1f%%）与 %s 同组"
              % (a, b, len(inter), b, leaked_imgs, total_b, rate, a))
        result["splits"]["%s_%s" % (a, b)] = {
            "overlap_groups": len(inter),
            "leaked_images_in_" + b: leaked_imgs,
            "total_images_in_" + b: total_b,
            "leak_rate_" + b: round(rate, 1),
        }

    if args.out:
        json.dump(result, open(args.out, "w", encoding="utf-8", newline="\n"),
                  ensure_ascii=False, indent=2)
        print("\n写入：", args.out)

    worst = max((v.get("leak_rate_test", 0) for v in result["splits"].values()), default=0)
    if worst > 0:
        print("\n结论：存在跨划分同组泄漏（最高 %.1f%%），这个划分上报的指标不能当作泛化能力。"
              % worst)
    else:
        print("\n结论：未发现跨划分同组重叠。")


if __name__ == "__main__":
    main()
