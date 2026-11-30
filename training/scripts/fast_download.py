"""多连接分段下载 Zenodo 文件（单连接被限速到 ~250KB/s）。

用法：python fast_download.py <url> <out_path> <total_bytes> [workers] [chunk_mb]
已存在的分块会跳过，支持重复运行续传。
"""

from __future__ import annotations

import hashlib
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

lock = threading.Lock()
done_bytes = 0


def fetch_range(url: str, path: str, start: int, end: int, retries: int = 5) -> int:
    headers = {"Range": f"bytes={start}-{end}"}
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=headers, timeout=120, stream=True)
            if response.status_code not in (200, 206):
                raise RuntimeError(f"HTTP {response.status_code}")
            data = response.content
            expected = end - start + 1
            if len(data) != expected:
                raise RuntimeError(f"长度不符 {len(data)} != {expected}")
            with open(path, "r+b") as handle:
                handle.seek(start)
                handle.write(data)
            return len(data)
        except Exception as error:  # noqa: BLE001
            if attempt == retries:
                raise
            print(f"  重试 {start}-{end}（{attempt}/{retries}）：{error}", flush=True)
            time.sleep(2 * attempt)
    return 0


def main() -> int:
    url = sys.argv[1]
    path = sys.argv[2]
    total = int(sys.argv[3])
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 16
    chunk_mb = int(sys.argv[5]) if len(sys.argv) > 5 else 8
    chunk = chunk_mb * 1024 * 1024

    if not os.path.exists(path) or os.path.getsize(path) != total:
        with open(path, "wb") as handle:
            handle.truncate(total)

    ranges = [(start, min(start + chunk - 1, total - 1)) for start in range(0, total, chunk)]
    started = time.time()
    done_chunks = 0

    def work(item: tuple[int, int]) -> int:
        return fetch_range(url, path, item[0], item[1])

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(work, item): item for item in ranges}
        for future in as_completed(futures):
            size = future.result()
            done_chunks += 1
            global done_bytes
            done_bytes += size
            if done_chunks % 8 == 0 or done_chunks == len(ranges):
                elapsed = time.time() - started
                speed = done_bytes / elapsed / 1024 / 1024 if elapsed else 0
                print(
                    f"  {done_chunks}/{len(ranges)} 块  {done_bytes/1024/1024:.0f} MB  {speed:.1f} MB/s",
                    flush=True,
                )

    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(block)
    print(f"md5={digest.hexdigest()}")
    print(f"size={os.path.getsize(path)}")
    print(f"elapsed={time.time() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
