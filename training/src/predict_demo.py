#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在测试集上跑几张推理，把带框结果拼成一张联系表（contact sheet）。

用途：报告里需要「看得见」的证据——指标是数字，框画在哪、死鱼有没有框住是另一回事。
本脚本只做离线抽检，不生成视频（视频叠加在推理服务里，不在训练工程）。
"""
import argparse
import glob
import os
import random
import sys

IMG_EXT = (".jpg", ".jpeg", ".png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--images", required=True, help="测试集图片目录")
    ap.add_argument("--out", required=True, help="输出目录（放单张图与 contact_sheet.jpg）")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cols", type=int, default=3)
    args = ap.parse_args()

    from ultralytics import YOLO
    import cv2
    from PIL import Image, ImageDraw

    files = []
    for e in IMG_EXT:
        files += glob.glob(os.path.join(args.images, "*" + e))
    if not files:
        sys.exit("没找到图片：%s" % args.images)
    random.Random(args.seed).shuffle(files)
    files = sorted(files[:args.n])

    os.makedirs(args.out, exist_ok=True)
    model = YOLO(args.weights)
    tiles = []
    for f in files:
        r = model.predict(f, conf=args.conf, verbose=False)[0]
        im = Image.fromarray(cv2.cvtColor(r.plot(), cv2.COLOR_BGR2RGB))
        im.thumbnail((420, 420))
        tiles.append((os.path.basename(f), im, len(r.boxes)))

    rows = (len(tiles) + args.cols - 1) // args.cols
    w, h = tiles[0][1].size
    pad, cap = 6, 18
    sheet = Image.new("RGB", (args.cols * (w + pad) + pad, rows * (h + cap + pad) + pad), (250, 250, 250))
    d = ImageDraw.Draw(sheet)
    for i, (name, im, k) in enumerate(tiles):
        x = pad + (i % args.cols) * (w + pad)
        y = pad + (i // args.cols) * (h + cap + pad)
        sheet.paste(im, (x, y))
        d.text((x, y + h + 3), "%s  |  %d boxes" % (name[:28], k), fill=(40, 40, 40))
        im.save(os.path.join(args.out, name))
    out = os.path.join(args.out, "contact_sheet.jpg")
    sheet.save(out, quality=92)
    print("写出：", out)
    print("单张：", args.out)
    print("框数：", [(t[0][:24], t[2]) for t in tiles])


if __name__ == "__main__":
    main()
