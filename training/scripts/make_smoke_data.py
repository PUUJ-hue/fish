"""生成一小份合成数据，只用于在 CPU 上验证训练链路能跑通。

图像是纯色背景加一个矩形，框和标签由生成过程直接写入 manifest，
不涉及任何真实养殖数据。产物写进 ``training/data/smoke``，不进 Git。
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw

import _path  # noqa: F401

from fish_train.data.manifest import write_manifest

IMAGE_SIZE = 320
FRAMES_PER_VIDEO = 5
VIDEO_GROUPS = {
    "train": ("smoke-v1", "smoke-v2", "smoke-v3"),
    "val": ("smoke-v4",),
}
BACKGROUNDS = ((30, 60, 80), (40, 70, 55), (25, 45, 65))
FISH_COLORS = ((180, 170, 150), (200, 190, 170))


def build_split(split: str, output_root: Path, seed: int) -> list[dict]:
    rng = random.Random(f"{seed}-{split}")
    frames = []
    for video in VIDEO_GROUPS[split]:
        for index in range(FRAMES_PER_VIDEO):
            frame_id = f"{video}#{index:04d}"
            image_path = Path("images") / video / f"{index:04d}.png"
            width, height = IMAGE_SIZE, IMAGE_SIZE
            x1 = rng.randint(20, 120)
            y1 = rng.randint(20, 120)
            box = [float(x1), float(y1), float(x1 + 90), float(y1 + 60)]
            image = Image.new("RGB", (width, height), rng.choice(BACKGROUNDS))
            draw = ImageDraw.Draw(image)
            draw.rectangle(box, fill=rng.choice(FISH_COLORS))
            target = output_root / image_path
            target.parent.mkdir(parents=True, exist_ok=True)
            image.save(target)
            frames.append(
                {
                    "frameId": frame_id,
                    "videoId": video,
                    "pondId": "SMOKE-01",
                    "imagePath": image_path.as_posix(),
                    "timestampMs": index * 200,
                    "width": width,
                    "height": height,
                    "scene": ["synthetic"],
                    "boxes": [
                        {
                            "xyxy": box,
                            "class": "fish",
                            "health": "LIVE" if index % 4 else "UNCERTAIN",
                        }
                    ],
                }
            )
    return frames


def main(argv: list[str] | None = None) -> int:
    default_root = Path(__file__).resolve().parents[1] / "data" / "smoke"
    parser = argparse.ArgumentParser(description="生成 smoke 用的合成数据")
    parser.add_argument("--out", default=str(default_root))
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    output_root = Path(args.out).resolve()
    for split in VIDEO_GROUPS:
        frames = build_split(split, output_root, args.seed)
        path = write_manifest(frames, output_root / f"{split}.jsonl")
        print(f"{split}: {len(frames)} 帧 -> {path}")
    print(f"数据根目录：{output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
