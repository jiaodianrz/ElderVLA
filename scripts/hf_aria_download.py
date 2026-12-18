#!/usr/bin/env python3
"""Download git-lfs files of a HuggingFace dataset repo through hf-mirror with aria2c.

Requires the repo to be cloned into local_dir with GIT_LFS_SKIP_SMUDGE=1.
Generates an aria2c input file for missing LFS files, runs aria2c in parallel,
and verifies file sizes afterwards (re-running missing files on transient errors).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from urllib.parse import quote


def missing_files(files, local_dir, clean=False):
    out = []
    for f in files:
        dst = os.path.join(local_dir, f["name"])
        if not (os.path.isfile(dst) and os.path.getsize(dst) == f["size"]):
            if clean and os.path.isfile(dst) and not os.path.exists(dst + ".aria2"):
                # remove stale LFS pointer / truncated file so aria2 can write it
                try:
                    os.remove(dst)
                except OSError:
                    pass
            out.append(f)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--local-dir", required=True)
    ap.add_argument("--endpoint", default="https://hf-mirror.com")
    ap.add_argument("--revision", default="main")
    ap.add_argument("-j", "--jobs", type=int, default=8)
    ap.add_argument("-x", "--max-conn-per-server", type=int, default=2)
    ap.add_argument("--rounds", type=int, default=5)
    args = ap.parse_args()

    local_dir = os.path.abspath(args.local_dir)
    out = subprocess.check_output(
        ["git", "-C", local_dir, "lfs", "ls-files", "--json"], text=True
    )
    files = [f for f in json.loads(out)["files"] if f.get("size", 0) > 0]
    total_bytes = sum(f["size"] for f in files)
    url_base = f"{args.endpoint}/datasets/{args.repo}/resolve/{args.revision}"
    print(f"repo={args.repo} files={len(files)} total={total_bytes/1e9:.2f} GB", flush=True)

    for rnd in range(1, args.rounds + 1):
        todo = missing_files(files, local_dir, clean=True)
        todo_bytes = sum(f["size"] for f in todo)
        have = total_bytes - todo_bytes
        print(f"=== round {rnd}: todo={len(todo)} files, {todo_bytes/1e9:.2f} GB (have {have/1e9:.2f} GB)", flush=True)
        if not todo:
            break
        inp = os.path.join(local_dir, f".aria2_input_{rnd}.txt")
        with open(inp, "w") as fh:
            for f in todo:
                url = url_base + "/" + quote(f["name"])
                fh.write(url + "\n")
                fh.write(f"  out={f['name']}\n")
        cmd = [
            "aria2c", "-i", inp, "--dir", local_dir,
            "-j", str(args.jobs), "-x", str(args.max_conn_per_server),
            "-s", str(args.max_conn_per_server), "-k", "1M",
            "--allow-overwrite=true", "--auto-file-renaming=false",
            "--max-tries=8", "--retry-wait=3", "--timeout=30",
            "--connect-timeout=20", "--lowest-speed-limit=0",
            "--summary-interval=30", "--console-log-level=warn",
            "--file-allocation=none", "--continue=true",
            "--optimize-concurrent-downloads=true",
        ]
        t0 = time.time()
        rc = subprocess.run(cmd).returncode
        got = total_bytes - sum(f["size"] for f in missing_files(files, local_dir))
        print(f"round {rnd} finished rc={rc} in {time.time()-t0:.0f}s, have {got/1e9:.2f}/{total_bytes/1e9:.2f} GB", flush=True)
        os.remove(inp)

    still = missing_files(files, local_dir)
    if still:
        print(f"FAILED {len(still)} files: {[f['name'] for f in still[:20]]}", flush=True)
        sys.exit(1)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
