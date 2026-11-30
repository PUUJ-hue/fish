#!/usr/bin/env bash
# 一条命令跑完：环境检查 →（可选）数据准备 → 训练 → 评估 → 导出 ONNX。
#
# 用法：
#   bash training/scripts/run_all.sh -c training/configs/exp-001-ras-mortdb.yaml
#   bash training/scripts/run_all.sh -c training/configs/exp-001-ras-mortdb.yaml \
#        --raw /root/autodl-tmp/fish/data/ras-mortdb/PA-RRanjan-RAS-MortDB-0b34f1f \
#        --data-root /root/autodl-tmp/fish/data/ras-mortdb-yolo
#   bash training/scripts/run_all.sh -c training/configs/exp-002-usis10k-seg.yaml \
#        --task segment --epochs 5 --batch 8 --device 0
#
# 未识别的参数原样传给 train.py / evaluate.py / export.py，
# 例如 --set train.patience=20、--name my-exp、--data-root /path。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${REPO_ROOT}"

CONFIG=""
RAW_DIR=""
DATA_ROOT=""
PYTHON_BIN="${FISH_PYTHON:-python3}"
RUN_TEST=0
SKIP_TRAIN=0
SKIP_EVAL=0
SKIP_EXPORT=0
PASSTHRU=()

log() { printf '\n=== %s ===\n' "$*"; }
die() { printf '错误：%s\n' "$*" >&2; exit 1; }
usage() { sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    -c|--config) CONFIG="$2"; shift 2 ;;
    --raw) RAW_DIR="$2"; shift 2 ;;
    --data-root) DATA_ROOT="$2"; PASSTHRU+=("--data-root" "$2"); shift 2 ;;
    --python) PYTHON_BIN="$2"; shift 2 ;;
    --with-test) RUN_TEST=1; shift ;;
    --skip-train) SKIP_TRAIN=1; shift ;;
    --skip-eval) SKIP_EVAL=1; shift ;;
    --skip-export) SKIP_EXPORT=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) PASSTHRU+=("$1"); shift ;;
  esac
done

[[ -n "${CONFIG}" ]] || die "缺少 -c/--config"
[[ -f "${CONFIG}" ]] || CONFIG="${REPO_ROOT}/${CONFIG}"
[[ -f "${CONFIG}" ]] || die "配置文件不存在：${CONFIG}"

log "环境检查"
"${PYTHON_BIN}" - <<'PY'
import sys

try:
    import torch
    import ultralytics
except ImportError as error:
    sys.exit(f"缺少依赖：{error}\n先执行 pip install ultralytics")

print(f"python      {sys.version.split()[0]}")
print(f"torch       {torch.__version__}  cuda={torch.cuda.is_available()}")
print(f"ultralytics {ultralytics.__version__}")
PY

if [[ -n "${RAW_DIR}" ]]; then
  log "数据准备"
  [[ -n "${DATA_ROOT}" ]] || die "--raw 需要同时给 --data-root"
  "${PYTHON_BIN}" training/scripts/prepare_ras_mortdb.py \
    --source "${RAW_DIR}" --out "${DATA_ROOT}"
fi

RUN_DIR=""
if [[ "${SKIP_TRAIN}" -eq 0 ]]; then
  log "训练"
  mkdir -p runs
  POINTER="${REPO_ROOT}/runs/.last-run-path"
  rm -f "${POINTER}"
  "${PYTHON_BIN}" training/scripts/train.py --config "${CONFIG}" \
    --pointer "${POINTER}" "${PASSTHRU[@]}" | tee training/last-train.log
  [[ -f "${POINTER}" ]] || die "训练没有产出 run 目录，检查上面的报错"
  RUN_DIR="$(cat "${POINTER}")"
  rm -f "${POINTER}"
else
  RUN_DIR="${FISH_RUN_DIR:-}"
  [[ -n "${RUN_DIR}" ]] || die "--skip-train 需要 FISH_RUN_DIR 指向已有 run 目录"
fi
[[ -d "${RUN_DIR}" ]] || die "run 目录不存在：${RUN_DIR}"

log "run 目录：${RUN_DIR}"

if [[ "${SKIP_EVAL}" -eq 0 ]]; then
  log "评估 val"
  "${PYTHON_BIN}" training/scripts/evaluate.py --config "${CONFIG}" \
    --weights "${RUN_DIR}/weights/best.pt" --split val \
    --out "${RUN_DIR}/eval-val.json" "${PASSTHRU[@]}"
  if [[ "${RUN_TEST}" -eq 1 ]]; then
    log "评估 test"
    "${PYTHON_BIN}" training/scripts/evaluate.py --config "${CONFIG}" \
      --weights "${RUN_DIR}/weights/best.pt" --split test \
      --out "${RUN_DIR}/eval-test.json" "${PASSTHRU[@]}"
  fi
fi

if [[ "${SKIP_EXPORT}" -eq 0 ]]; then
  log "导出 ONNX"
  "${PYTHON_BIN}" training/scripts/export.py --config "${CONFIG}" \
    --weights "${RUN_DIR}/weights/best.pt" \
    --out "${RUN_DIR}/export/model.onnx" "${PASSTHRU[@]}"
fi

log "完成"
printf 'run      %s\n' "${RUN_DIR}"
printf 'best.pt  %s\n' "${RUN_DIR}/weights/best.pt"
[[ -f "${RUN_DIR}/summary.json" ]] && printf 'summary  %s\n' "${RUN_DIR}/summary.json"
[[ -f "${RUN_DIR}/eval-val.json" ]] && printf 'eval     %s\n' "${RUN_DIR}/eval-val.json"
[[ -f "${RUN_DIR}/export/model.onnx" ]] && printf 'onnx     %s\n' "${RUN_DIR}/export/model.onnx"
exit 0
