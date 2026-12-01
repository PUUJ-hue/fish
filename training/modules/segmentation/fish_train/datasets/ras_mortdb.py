"""RAS-MortDB → Ultralytics 两类检测数据集。

输入是解压后的原始包：

```text
<src>/dataset/{train,valid,test}/images/*.jpg
<src>/dataset/{train,valid,test}/labels/*.txt      # class cx cy w h，归一化
```

输出是 Ultralytics 认的目录：

```text
<out>/images/{train,val,test}/
<out>/labels/{train,val,test}/
<out>/data.yaml
```

原数据集只有 ``Dead`` / ``Live`` 两个类别，课程里用 ``live_fish`` / ``dead_fish``，
索引映射由 ``RAS_MORTDB_SOURCE_TO_TARGET`` 给出，不做字母序猜测。
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Sequence

from ..labels import CLASSES, RAS_MORTDB_SOURCE_TO_TARGET
from .source_key import assert_no_leaks, find_leaks
from .yolo_yaml import write_data_yaml

SPLIT_MAP = {"train": "train", "valid": "val", "test": "test"}
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".bmp")


@dataclass
class ConvertReport:
    output_root: str
    data_yaml: str
    images: dict[str, int] = field(default_factory=dict)
    boxes_by_class: dict[str, dict[str, int]] = field(default_factory=dict)
    empty_labels: dict[str, int] = field(default_factory=dict)
    missing_labels: dict[str, int] = field(default_factory=dict)
    leaks: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "outputRoot": self.output_root,
            "dataYaml": self.data_yaml,
            "images": self.images,
            "boxesByClass": self.boxes_by_class,
            "emptyLabels": self.empty_labels,
            "missingLabels": self.missing_labels,
            "leaks": self.leaks,
        }


def _parse_label_file(path: Path, mapping: Mapping[int, int]) -> list[tuple[int, list[float]]]:
    rows: list[tuple[int, list[float]]] = []
    text = path.read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 5:
            raise ValueError(f"{path}:{lineno} 需要 5 列（class cx cy w h），实际 {len(parts)} 列")
        try:
            source_class = int(parts[0])
            values = [float(value) for value in parts[1:]]
        except ValueError:
            raise ValueError(f"{path}:{lineno} 含非数字：{line!r}") from None
        if source_class not in mapping:
            raise ValueError(
                f"{path}:{lineno} 未知类别索引 {source_class}，映射表里只有 {sorted(mapping)}"
            )
        if not all(0.0 <= value <= 1.0 for value in values):
            raise ValueError(f"{path}:{lineno} 坐标未归一化：{values}")
        if values[2] <= 0 or values[3] <= 0:
            raise ValueError(f"{path}:{lineno} 宽或高为 0：{values}")
        rows.append((mapping[source_class], values))
    return rows


def _place(source_image: Path, target_image: Path, link: str) -> None:
    target_image.parent.mkdir(parents=True, exist_ok=True)
    if target_image.exists() or target_image.is_symlink():
        return
    if link in {"symlink", "auto"}:
        try:
            os.symlink(source_image.resolve(), target_image)
            return
        except (OSError, NotImplementedError):
            if link == "symlink":
                raise
    if link in {"hardlink", "auto"}:
        try:
            os.link(source_image, target_image)
            return
        except OSError:
            if link == "hardlink":
                raise
    shutil.copy2(source_image, target_image)


def convert_ras_mortdb(
    source: str | Path,
    output: str | Path,
    *,
    classes: Sequence[str] = CLASSES,
    mapping: Mapping[int, int] = RAS_MORTDB_SOURCE_TO_TARGET,
    link: str = "auto",
) -> ConvertReport:
    source_root = Path(source)
    output_root = Path(output)
    dataset_dir = source_root / "dataset"
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"{dataset_dir} 不存在，检查是否指向解压后的包根目录")
    if link not in {"auto", "symlink", "hardlink", "copy"}:
        raise ValueError("link 只能是 auto / symlink / hardlink / copy")

    report = ConvertReport(output_root=str(output_root), data_yaml="")
    names = list(classes)
    split_names: dict[str, list[Path]] = {}

    for source_split, target_split in SPLIT_MAP.items():
        image_dir = dataset_dir / source_split / "images"
        label_dir = dataset_dir / source_split / "labels"
        if not image_dir.is_dir():
            continue
        images = sorted(p for p in image_dir.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
        split_names[target_split] = images
        counts = {name: 0 for name in names}
        empty = 0
        missing = 0
        for image in images:
            label_source = label_dir / f"{image.stem}.txt"
            target_label = output_root / "labels" / target_split / f"{image.stem}.txt"
            target_label.parent.mkdir(parents=True, exist_ok=True)
            if label_source.is_file():
                rows = _parse_label_file(label_source, mapping)
            else:
                rows = []
                missing += 1
            if not rows:
                empty += 1
            lines = []
            for target_class, values in rows:
                lines.append(
                    f"{target_class} " + " ".join(f"{value:.6f}" for value in values)
                )
                counts[names[target_class]] += 1
            target_label.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
            _place(image, output_root / "images" / target_split / image.name, link)
        report.images[target_split] = len(images)
        report.boxes_by_class[target_split] = counts
        report.empty_labels[target_split] = empty
        report.missing_labels[target_split] = missing

    if not report.images:
        raise ValueError(f"{dataset_dir} 下没有找到任何图像")

    report.leaks = find_leaks(split_names)
    assert_no_leaks(split_names)

    data_yaml = write_data_yaml(
        output_root / "data.yaml",
        output_root,
        {split: f"images/{split}" for split in split_names},
        names,
    )
    report.data_yaml = str(data_yaml)
    return report
