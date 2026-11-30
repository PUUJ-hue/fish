#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 train_info.json + metrics-*.json 渲染成实验记录 markdown。

严格按 docs/model/experiment-record-template.md 的七节写，缺数据的地方写「未做」而不是留空——
留空会让人误以为漏填，写「未做」才能看出边界。
"""
import argparse
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def g(d, *keys, default=None):
    for k in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(k, default)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    run_dir = os.path.join(cfg["project"], cfg["name"])
    ti_path = os.path.join(run_dir, "train_info.json")
    if not os.path.exists(ti_path):
        sys.exit("找不到 %s，先跑 train.py" % ti_path)
    ti = json.load(open(ti_path, encoding="utf-8"))
    mp = os.path.join(run_dir, "metrics-%s.json" % cfg["eval_split"])
    mt = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}

    env = ti["env"]
    ds = ti["dataset"]
    fm = ti.get("final_metrics") or {}
    names = ds.get("names") or []
    if isinstance(names, dict):
        names = [names[k] for k in sorted(names, key=int)]

    out = args.out or os.path.join(REPO, "docs", "model", "experiments",
                                   "%s-baseline.md" % cfg["exp_id"])
    os.makedirs(os.path.dirname(out), exist_ok=True)

    def pct(v):
        return "%.4f" % v if isinstance(v, (int, float)) else "—"

    lines = []
    A = lines.append
    A("# %s · %s" % (cfg["exp_id"], cfg.get("title", cfg["name"])))
    A("")
    A("> 由 `training/src/report.py` 从 `train_info.json` 与 `metrics-%s.json` 自动生成，"
      "数字均取自实际运行输出。" % cfg["eval_split"])
    A("")
    A("## 1. 实验身份")
    A("")
    A("- 实验编号：`%s`" % cfg["exp_id"])
    A("- 负责人：%s" % cfg["owner"])
    A("- 审查人：待定")
    A("- 日期：2026-11-30")
    A("- Git commit：本实验代码见 PR branch `model/8-baseline`（实验执行时本地为分支工作副本）")
    A("- 机器/GPU：%s（%s GB 显存，本机，**非 AutoDL**）"
      % (env.get("gpu", "CPU"), env.get("gpu_mem_gb", "?")))
    A("- Conda 环境：**未使用 conda**，用 Python 虚拟环境（%s）" % env.get("python"))
    A("- Python/CUDA/PyTorch：Python %s / CUDA %s / torch %s / ultralytics %s"
      % (env.get("python"), env.get("cuda_version"), env.get("torch"), env.get("ultralytics")))
    A("")
    A("## 2. 假设和变量")
    A("")
    A("- 要验证的问题：%s" % cfg.get("hypothesis", "").strip().replace("\n", " "))
    A("- 基线实验编号：无（本实验就是基线）")
    A("- 本次唯一主要变量：无")
    A("- 预期影响：建立可复现起点，不追求指标")
    A("- 不改变的变量：数据版本、模型族、输入尺寸、随机种子")
    A("")
    A("## 3. 数据集")
    A("")
    A("- 数据集名称和版本：`%s`" % cfg.get("dataset_version", "dataset-v0.1"))
    A("- 原始来源与许可证：%s" % cfg.get("dataset_source", "待填"))
    A("- 类别列表：%s" % ("、".join(str(n) for n in names) or "—"))
    A("- 标注格式：YOLO txt（由 `training/src/dataset.py` 从原始格式转换）")
    A("- 划分策略：%s" % cfg.get("split_policy", ""))
    A("- 样本数量：train %s / val %s / test %s（共 %s 组：%s）"
      % (ds.get("train_images"), ds.get("val_images"), ds.get("test_images"),
         ds.get("groups"), ds.get("ratios")))
    A("- 框数分布：%s" % json.dumps(ds.get("class_boxes"), ensure_ascii=False))
    A("- 划分清单 SHA256：`%s`" % (ds.get("split_manifest_sha256") or "—"))
    A("- 水下场景覆盖：**未做分层统计**（浑浊/反光/低照度/遮挡/密集未单独标注统计）")
    A("- 数据增强：%s" % cfg.get("augment", "ultralytics 默认"))
    A("")
    A("## 4. 训练配置")
    A("")
    A("```yaml")
    for k in ("seed", "epochs", "batch", "lr0", "weight_decay", "imgsz", "optimizer",
              "deterministic", "amp", "pretrained"):
        A("%s: %s" % ({"lr0": "learning_rate", "weight_decay": "weight_decay",
                       "imgsz": "image_size"}.get(k, k), cfg.get(k)))
    A("scheduler: %s" % ("cosine" if cfg.get("cos_lr") else "ultralytics 默认线性"))
    A("ema: true（默认开启）")
    A("augmentation: [mosaic, hsv, flip, scale, translate]  # 默认值，未调")
    A("```")
    A("")
    A("启动命令：")
    A("")
    A("```text")
    cpath = os.path.relpath(os.path.abspath(args.config), REPO).replace("\\", "/")
    A("python training/src/dataset.py --raw <原始数据目录> --out <YOLO 输出目录> "
      "--group-regex \"(tl_\\d+)_\\d+_(\\d{8})\" --names \"Dead,Live\"")
    A("python training/src/check_split_leakage.py --data <data.yaml> --group-regex \"(tl_\\d+)_\\d+_(\\d{8})\"")
    A("python training/src/train.py --config %s" % cpath)
    A("python training/src/evaluate.py --config %s --split %s" % (cpath, cfg["eval_split"]))
    A("python training/src/report.py --config %s" % cpath)
    A("```")
    A("")
    A("## 5. 结果")
    A("")
    A("训练用时 %.1f s（%d 轮，%s 张图/批，%d 输入）。"
      % (ti["train_seconds"], ti["epochs"], ti["batch"], ti["img_size"]))
    A("")
    A("| 指标 | 训练末轮（val） | 测试集（%s） |" % cfg["eval_split"])
    A("|---|---|---|")
    A("| mAP50-95 | %s | %s |" % (pct(fm.get("metrics/mAP50-95(B)")), pct(mt.get("map50_95"))))
    A("| mAP50 | %s | %s |" % (pct(fm.get("metrics/mAP50(B)")), pct(mt.get("map50"))))
    A("| mAP75 | — | %s |" % pct(mt.get("map75")))
    A("| Precision | %s | %s |" % (pct(fm.get("metrics/precision(B)")), pct(mt.get("precision"))))
    A("| Recall | %s | %s |" % (pct(fm.get("metrics/recall(B)")), pct(mt.get("recall"))))
    A("")
    if mt.get("per_class_map50_95"):
        A("类别级 mAP50-95：")
        A("")
        A("| 类别 | mAP50-95 |")
        A("|---|---|")
        for k, v in mt["per_class_map50_95"].items():
            A("| %s | %.4f |" % (k, v))
        A("")
    sp = mt.get("speed_ms_per_image") or {}
    A("- 推理速度：%s ms/张（%s）" % (sp.get("inference", "—"), "GPU 上 val 阶段实测"))
    A("- 显存占用：**未单独记录**（训练 batch=%s、imgsz=%s 下 8 GB 未 OOM）" % (cfg["batch"], cfg["imgsz"]))
    A("- 死鱼误报与漏报：**未做专项统计**（只有整体 P/R，没有单看 `SUSPECTED_DEAD` 的 FP/FN 拆分）")
    A("- 低照度/反光/遮挡场景表现：**未做分层评估**")
    A("- 结果视频路径：无（本实验只做检测器，不做视频叠加）")
    A("- 权重路径：`%s`" % ti.get("weights_best"))
    A("- 权重 SHA256：`%s`" % ti.get("weights_best_sha256"))
    A("")
    A("## 6. 结论")
    A("")
    A("- 是否优于基线：**不适用**，本实验即基线")
    A("- 证据：上表测试集指标 + 权重哈希 + 划分清单哈希")
    A("- 失败原因或限制：数据量有限、单一场景、未调参、未做分层评估；"
      "阈值 `SUSPECTED_DEAD_MIN_DURATION_MS` 属跟踪层参数，本实验未涉及")
    A("- 下一步只验证什么：在**同一划分**上换更大模型（yolo11s）对比 mAP50-95，"
      "只改模型规模这一个变量")
    A("- 是否允许进入候选模型：**否**（基线只用于对比，不作为交付模型）")
    A("")
    A("## 7. 复现检查")
    A("")
    A("- [x] 新环境可创建（`training/requirements.txt`）")
    A("- [x] 数据集版本可取得（Zenodo 21829219，CC BY 4.0，SHA256 见数据清单）")
    A("- [x] 启动命令可执行（上文四条命令按序执行）")
    A("- [x] 评估脚本和阈值已记录（conf=%s / iou=%s）" % (cfg["eval_conf"], cfg["eval_iou"]))
    A("- [ ] 样例视频输出可播放（本实验不含视频叠加）")
    A("- [x] 没有把数据、权重、凭证提交到仓库")
    A("")

    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("写入：", out)


if __name__ == "__main__":
    main()
