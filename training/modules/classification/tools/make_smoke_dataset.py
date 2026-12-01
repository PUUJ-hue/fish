"""生成一份极小的合成数据集，用于在 CPU 上验证整条链路。

只给 ``configs/smoke*.yaml`` 用：图像是纯色背景加一个矩形，标签由生成过程直接写入。
产物写进 ``training/data/smoke-*``，不进 Git。结果不能写进实验结论。
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw

import _path  # noqa: F401

from fish_train.datasets.yolo_yaml import write_data_yaml

IMAGE_SIZE = 96
SPLITS = {"train": 8, "val": 4}
BACKGROUNDS = ((30, 60, 80), (40, 70, 55), (25, 45, 65))
FISH_COLORS = ((180, 170, 150), (200, 190, 170))


def _polygon(x1: int, y1: int, x2: int, y2: int) -> list[tuple[int, int]]:
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def _label_line(task: str, class_id: int, box: list[int]) -> str:
    x1, y1, x2, y2 = box
    if task == "detect":
        cx = (x1 + x2) / 2 / IMAGE_SIZE
        cy = (y1 + y2) / 2 / IMAGE_SIZE
        w = (x2 - x1) / IMAGE_SIZE
        h = (y2 - y1) / IMAGE_SIZE
        return f"{class_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"
    points = " ".join(
        f"{px / IMAGE_SIZE:.6f} {py / IMAGE_SIZE:.6f}"
        for px, py in _polygon(x1, y1, x2, y2)
    )
    return f"{class_id} {points}"


def build_split(task: str, split: str, count: int, out: Path, seed: int) -> int:
    rng = random.Random(f"{seed}-{task}-{split}")
    image_dir = out / "images" / split
    label_dir = out / "labels" / split
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        x1 = rng.randint(8, 40)
        y1 = rng.randint(8, 40)
        box = [x1, y1, x1 + rng.randint(24, 40), y1 + rng.randint(18, 32)]
        image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), rng.choice(BACKGROUNDS))
        ImageDraw.Draw(image).rectangle(box, fill=rng.choice(FISH_COLORS))
        name = f"{split}-{index:03d}"
        image.save(image_dir / f"{name}.png")
        if task == "segment":
            # 分割训练必须有掩码：死鱼没有掩码样本，所以只出 live_fish。
            lines = [_label_line(task, 0, box)]
        else:
            # 检测把两类都造一点，验证类别映射不会崩。
            lines = [_label_line(task, 0 if index % 3 else 1, box)]
        (label_dir / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 smoke 用合成数据集")
    parser.add_argument("--task", choices=["detect", "segment"], default="segment")
    parser.add_argument("--out", default=None)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    default_root = Path(__file__).resolve().parents[1] / "data" / f"smoke-{args.task}"
    out = Path(args.out).resolve() if args.out else default_root
    classes = ["live_fish", "dead_fish"] if args.task == "detect" else ["live_fish"]

    for split, count in SPLITS.items():
        build_split(args.task, split, count, out, args.seed)
        print(f"{split}: {count} 张 -> {out / 'images' / split}")
    yaml_path = write_data_yaml(
        out / "data.yaml",
        out,
        {split: f"images/{split}" for split in SPLITS},
        classes,
    )
    print(f"data.yaml -> {yaml_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
