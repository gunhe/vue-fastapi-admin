#!/usr/bin/env python3
"""cache_paddlex_models.py —— 预下载并打包 PaddleOCR / PaddleX 模型缓存

用法:
  python cache_paddlex_models.py                          # 下载到默认缓存目录
  python cache_paddlex_models.py --dest /data/paddlex      # 指定缓存目录
  python cache_paddlex_models.py --archive /tmp/pdx.tgz    # 顺便打包
  python cache_paddlex_models.py --check                   # 只检查已有缓存，不下载
  python cache_paddlex_models.py --source huggingface      # 换模型源

说明:
  --check 模式不 import paddleocr，可在生产机上快速判断模型是否已就绪。
"""

from __future__ import annotations

import argparse
import os
import sys
import tarfile
import threading
import time
from pathlib import Path


def dir_size(path: Path) -> tuple[int, int]:
    """返回 (文件数, 总字节数)"""
    n = 0
    total = 0
    if not path.exists():
        return 0, 0
    for p in path.rglob("*"):
        if p.is_file():
            n += 1
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return n, total


def human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def start_monitor(cache_dir: Path, interval: float = 5.0):
    """后台每 5 秒打印一次缓存增长，用来判断是卡住还是在下载。"""
    stop = threading.Event()
    last = {"n": 0, "b": 0}

    def loop():
        while not stop.wait(interval):
            n, b = dir_size(cache_dir)
            delta = b - last["b"]
            last["n"], last["b"] = n, b
            flag = "" if delta > 0 else "  <-- 无增长，可能卡住"
            print(f"[monitor] 文件 {n} 个 / {human(b)} (+{human(delta)}){flag}", flush=True)

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return stop


def apply_env(source: str, dest: str | None, verbose: bool) -> Path:
    """必须在 import paddleocr 之前调用。"""
    os.environ.setdefault("PADDLE_PDX_MODEL_SOURCE", source)
    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    if verbose:
        os.environ.setdefault("PADDLE_PDX_LOGGING_LEVEL", "INFO")

    if dest:
        cache = Path(dest).expanduser().resolve()
        os.environ["PADDLE_PDX_CACHE_HOME"] = str(cache)
    else:
        env_cache = os.environ.get("PADDLE_PDX_CACHE_HOME")
        cache = Path(env_cache).expanduser() if env_cache else Path.home() / ".paddlex"

    cache.mkdir(parents=True, exist_ok=True)
    return cache


def build_ocr(threads: int):
    """用和业务代码一致的 CPU 配置初始化，确保缓存的是同一批模型。"""
    from paddleocr import PaddleOCR

    try:
        return PaddleOCR(
            lang="ch",
            device="cpu",
            enable_mkldnn=False,
            engine="paddle_static",
            engine_config={
                "run_mode": "paddle",
                "enable_new_ir": False,
                "cpu_threads": threads,
            },
        )
    except (TypeError, ValueError) as e:
        print(f"[warn] engine=paddle_static 不可用({e})，回退默认 CPU 配置", flush=True)
        return PaddleOCR(lang="ch", device="cpu", enable_mkldnn=False)


def archive(cache_dir: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"[archive] 打包 {cache_dir} -> {out}", flush=True)
    with tarfile.open(out, "w:gz") as tar:
        tar.add(cache_dir, arcname=cache_dir.name)
    print(f"[archive] 完成 {human(out.stat().st_size)}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="预下载 PaddleOCR 模型")
    ap.add_argument("--dest", help="缓存目录，默认 ~/.paddlex")
    ap.add_argument("--source", default="modelscope",
                    help="模型源: modelscope / huggingface / bos / aistudio（默认 modelscope）")
    ap.add_argument("--archive", help="下载完成后打包到该路径，如 /tmp/paddlex-models.tgz")
    ap.add_argument("--check", action="store_true", help="只检查缓存，不下载")
    ap.add_argument("--threads", type=int, default=4, help="CPU 线程数，默认 4")
    ap.add_argument("--quiet", action="store_true", help="不打印后台进度")
    args = ap.parse_args()

    cache_dir = apply_env(args.source, args.dest, verbose=not args.quiet)

    print(f"[env] PADDLE_PDX_MODEL_SOURCE={os.environ['PADDLE_PDX_MODEL_SOURCE']}", flush=True)
    print(f"[env] PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK="
          f"{os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK']}", flush=True)
    print(f"[env] 缓存目录={cache_dir}", flush=True)

    n, b = dir_size(cache_dir)
    print(f"[state] 当前缓存: {n} 个文件 / {human(b)}", flush=True)

    if args.check:
        if n == 0:
            print("[check] 缓存为空，需要先在有网机器上预下载", flush=True)
            return 1
        print("[check] 缓存已存在，可离线启动", flush=True)
        for d in sorted(cache_dir.iterdir()):
            if d.is_dir():
                dn, db = dir_size(d)
                print(f"  - {d.name}: {dn} 个文件 / {human(db)}", flush=True)
        return 0

    stop = None if args.quiet else start_monitor(cache_dir)
    t0 = time.time()
    try:
        print("[download] 初始化 PaddleOCR（首次会下载模型，耐心等）...", flush=True)
        ocr = build_ocr(args.threads)
        print("[download] 初始化完成", flush=True)
        del ocr
    finally:
        if stop:
            stop.set()
        elapsed = time.time() - t0

    n2, b2 = dir_size(cache_dir)
    print(f"[done] 耗时 {elapsed:.1f}s，缓存 {n2} 个文件 / {human(b2)} "
          f"(新增 {human(max(0, b2 - b))})", flush=True)

    if args.archive:
        archive(cache_dir, Path(args.archive).expanduser())

    if n2 == 0:
        print("[error] 缓存仍为空，说明下载没成功，检查网络/代理/模型源", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())