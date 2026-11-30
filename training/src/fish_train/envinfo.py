"""运行环境记录：Python、PyTorch、CUDA、GPU 和代码 commit。

实验记录要求可复现，所以这些值在开始训练时就写进 run 目录，
不靠事后回忆。
"""

from __future__ import annotations

import platform
import subprocess
from pathlib import Path
from typing import Any


def _git(args: list[str]) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def git_commit() -> str | None:
    return _git(["rev-parse", "HEAD"])


def git_dirty() -> bool | None:
    status = _git(["status", "--porcelain"])
    if status is None:
        return None
    return bool(status)


def collect_env() -> dict[str, Any]:
    info: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "gitCommit": git_commit(),
        "gitDirty": git_dirty(),
        "cwd": str(Path.cwd()),
    }
    try:
        import torch
    except ImportError:
        info["torch"] = None
        return info
    info["torch"] = torch.__version__
    info["cuda"] = torch.version.cuda
    info["cudnn"] = torch.backends.cudnn.version()
    if torch.cuda.is_available():
        info["gpus"] = [
            torch.cuda.get_device_name(index) for index in range(torch.cuda.device_count())
        ]
    else:
        info["gpus"] = []
    return info
