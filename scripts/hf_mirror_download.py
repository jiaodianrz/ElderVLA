#!/usr/bin/env python3
"""Download git-lfs files of a HuggingFace dataset repo through hf-mirror.

Assumes the repo has already been cloned into local_dir with
GIT_LFS_SKIP_SMUDGE=1 (so non-LFS files are present and .git holds pointers).
Each LFS file is fetched from https://hf-mirror.com/datasets/<repo>/resolve/main/<path>
using persistent HTTP sessions (keep-alive) with parallel workers, retries and
size verification.
"""
import argparse
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote

import requests

TLS = threading.local()
LOCK = threading.Lock()
STATE = {"done": 0, "bytes": 0, "total_files": 0, "total_bytes": 0, "t0": time.time(), "failed": []}


def get_session():
    s = getattr(TLS, "session", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": "hf-mirror-dl/1.0"})
        adapter = requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=4, max_retries=0)
        s.mount("https://", adapter)
        TLS.session = s
    return s


def log(msg):
    with LOCK:
        print(msg, flush=True)


def progress():
    with LOCK:
        d = STATE["done"]
        n = STATE["total_files"]
        b = STATE["bytes"]
        tb = STATE["total_bytes"]
        dt = time.time() - STATE["t0"]
        if d % 100 == 0 or d == n:
            rate = b / 1e6 / max(dt, 1e-6)
            print(
                f"[{d}/{n}] {b/1e9:.2f}/{tb/1e9:.2f} GB avg {rate:.1f} MB/s elapsed {dt:.0f}s",
                flush=True,
            )


def fetch_one(url_base, local_dir, f):
    rel = f["name"]
    size = f["size"]
    dst = os.path.join(local_dir, rel)
    if os.path.isfile(dst) and os.path.getsize(dst) == size:
        with LOCK:
            STATE["done"] += 1
            STATE["bytes"] += size
        progress()
        return None
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".part"
    url = url_base + "/" + quote(rel)
    last_err = None
    for attempt in range(8):
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
            s = get_session()
            with s.get(url, stream=True, timeout=(12, 180), allow_redirects=True) as r:
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}")
                with open(tmp, "wb") as fh:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        if chunk:
                            fh.write(chunk)
            got = os.path.getsize(tmp)
            if got != size:
                raise RuntimeError(f"size mismatch got {got} want {size}")
            os.replace(tmp, dst)
            with LOCK:
                STATE["done"] += 1
                STATE["bytes"] += size
            progress()
            return None
        except Exception as e:
            last_err = e
            # drop the thread-local session so a stale keep-alive connection
            # is not reused after an error
            s = getattr(TLS, "session", None)
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass
                TLS.session = None
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            time.sleep(min(2 ** attempt, 10))
    with LOCK:
        STATE["failed"].append(rel)
    log(f"FAILED {rel}: {last_err}")
    return rel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="e.g. hssd/hssd-hab")
    ap.add_argument("--local-dir", required=True)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--endpoint", default="https://hf-mirror.com")
    args = ap.parse_args()

    local_dir = os.path.abspath(args.local_dir)
    out = subprocess_check_output(["git", "-C", local_dir, "lfs", "ls-files", "--json"])
    files = [f for f in json.loads(out)["files"] if f.get("size", 0) > 0]
    STATE["total_files"] = len(files)
    STATE["total_bytes"] = sum(f["size"] for f in files)
    url_base = f"{args.endpoint}/datasets/{args.repo}/resolve/main"
    log(f"repo={args.repo} files={STATE['total_files']} total={STATE['total_bytes']/1e9:.2f} GB workers={args.workers}")

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(fetch_one, url_base, local_dir, f) for f in files]
        for fut in as_completed(futs):
            fut.result()

    log(f"DONE done={STATE['done']} failed={len(STATE['failed'])}")
    if STATE["failed"]:
        import sys
        sys.exit(1)


def subprocess_check_output(cmd):
    import subprocess
    return subprocess.check_output(cmd, text=True)


if __name__ == "__main__":
    main()
