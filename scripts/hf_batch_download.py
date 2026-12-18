#!/usr/bin/env python3
"""Download git-lfs files of a HuggingFace dataset repo via hf-mirror batch API.

Instead of resolving each file separately through hf-mirror (which is heavily
rate limited), request signed download URLs in batches via the git-lfs batch
API, then download from the CDN with aria2c in parallel.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import requests

BATCH_URL = "https://hf-mirror.com/datasets/{repo}.git/info/lfs/objects/batch"
HEADERS = {
    "Accept": "application/vnd.git-lfs+json",
    "Content-Type": "application/vnd.git-lfs+json",
    "User-Agent": "git-lfs/3.4.1",
}


def missing_files(files, local_dir, clean=False):
    out = []
    for f in files:
        dst = os.path.join(local_dir, f["name"])
        if not (os.path.isfile(dst) and os.path.getsize(dst) == f["size"]):
            if clean and os.path.isfile(dst) and not os.path.exists(dst + ".aria2"):
                try:
                    os.remove(dst)
                except OSError:
                    pass
            out.append(f)
    return out


def request_batch(repo, objs):
    url = BATCH_URL.format(repo=repo)
    body = {
        "operation": "download",
        "transfers": ["basic"],
        "objects": [{"oid": f["oid"], "size": f["size"]} for f in objs],
    }
    body_path = os.path.join("/tmp", f"lfs_batch_body_{os.getpid()}.json")
    with open(body_path, "w") as fh:
        json.dump(body, fh)
    last = None
    try:
        for attempt in range(12):
            r = subprocess.run(
                [
                    "curl", "-sS", "--http2", "--max-time", "45", "-w", "\n%{http_code}",
                    "-H", "Accept: application/vnd.git-lfs+json",
                    "-H", "Content-Type: application/vnd.git-lfs+json",
                    "-d", f"@{body_path}", url,
                ],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            out = r.stdout.decode(errors="replace")
            if "\n" in out:
                payload, code = out.rsplit("\n", 1)
            else:
                payload, code = out, ""
            if code == "200":
                try:
                    return json.loads(payload)
                except Exception as e:
                    last = f"json error: {e}"
            else:
                last = f"rc={r.returncode} code={code} {r.stderr.decode(errors='ignore')[:120]}"
            time.sleep(min(2 ** attempt, 15))
    finally:
        try:
            os.remove(body_path)
        except OSError:
            pass
    raise RuntimeError(f"batch request failed: {last}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--local-dir", required=True)
    ap.add_argument("--batch-size", type=int, default=500)
    ap.add_argument("-j", "--jobs", type=int, default=16)
    ap.add_argument("-x", "--max-conn-per-server", type=int, default=2)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0, help="download at most N files (testing)")
    args = ap.parse_args()

    local_dir = os.path.abspath(args.local_dir)
    out = subprocess.check_output(
        ["git", "-C", local_dir, "lfs", "ls-files", "--json"], text=True
    )
    files = [f for f in json.loads(out)["files"] if f.get("size", 0) > 0]
    if args.limit:
        files = files[: args.limit]
    by_oid = {f["oid"]: f for f in files}
    total_bytes = sum(f["size"] for f in files)
    print(f"repo={args.repo} files={len(files)} total={total_bytes/1e9:.2f} GB", flush=True)
    t_start = time.time()
    done_bytes = 0

    for rnd in range(1, args.rounds + 1):
        todo = missing_files(files, local_dir, clean=True)
        print(f"=== round {rnd}: todo={len(todo)} files", flush=True)
        if not todo:
            break
        for bi in range(0, len(todo), args.batch_size):
            chunk = todo[bi : bi + args.batch_size]
            resp = request_batch(args.repo, chunk)
            entries = []
            for o in resp.get("objects", []):
                f = by_oid.get(o["oid"])
                if not f:
                    continue
                act = (o.get("actions") or {}).get("download")
                if not act or not act.get("href"):
                    continue
                entries.append((f, act))
            if not entries:
                time.sleep(2)
                continue
            inp = os.path.join(local_dir, f".aria2_batch_{rnd}_{bi}.txt")
            with open(inp, "w") as fh:
                for f, act in entries:
                    fh.write(act["href"] + "\n")
                    fh.write(f"  out={f['name']}\n")
                    for hk, hv in (act.get("header") or {}).items():
                        fh.write(f"  header={hk}: {hv}\n")
            cmd = [
                "aria2c", "-i", inp, "--dir", local_dir,
                "-j", str(args.jobs), "-x", str(args.max_conn_per_server),
                "-s", str(args.max_conn_per_server), "-k", "1M",
                "--allow-overwrite=true", "--auto-file-renaming=false",
                "--max-tries=5", "--retry-wait=2", "--timeout=30",
                "--connect-timeout=20", "--lowest-speed-limit=0",
                "--summary-interval=60", "--console-log-level=warn",
                "--file-allocation=none", "--continue=true",
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL)
            try:
                os.remove(inp)
            except OSError:
                pass
            got = total_bytes - sum(f["size"] for f in missing_files(files, local_dir))
            dt = time.time() - t_start
            print(
                f"batch {bi//args.batch_size+1}/{(len(todo)+args.batch_size-1)//args.batch_size} "
                f"sent={len(entries)} overall={got/1e9:.2f}/{total_bytes/1e9:.2f} GB "
                f"avg={got/1e6/max(dt,1e-6):.1f} MB/s elapsed={dt:.0f}s",
                flush=True,
            )

    still = missing_files(files, local_dir)
    still_bytes = sum(f["size"] for f in still)
    print(f"remaining missing={len(still)} ({still_bytes/1e6:.1f} MB): {[f['name'] for f in still[:10]]}", flush=True)
    if still:
        sys.exit(1)
    print(f"ALL DONE in {time.time()-t_start:.0f}s", flush=True)


if __name__ == "__main__":
    main()
