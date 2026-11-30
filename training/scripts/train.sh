#!/usr/bin/env bash
# 只跑训练。参数全部转发给 training/scripts/train.py，例如：
#   bash training/scripts/train.sh -c training/configs/exp-001-ras-mortdb.yaml --epochs 3 --device 0
#   bash training/scripts/train.sh -c configs/exp-002-usis10k-seg.yaml --task segment
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${REPO_ROOT}"

if [[ $# -eq 0 ]]; then
  sed -n '2,5p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit 1
fi

exec "${FISH_PYTHON:-python3}" training/scripts/train.py "$@"
