#!/usr/bin/env python3
"""Download git-lfs files of a HuggingFace dataset repo via hf-mirror.

Pipeline:
  * Request signed CDN download URLs through the git-lfs batch API on
    hf-mirror (body kept <= ~1230 bytes: hf-mirror hangs on larger bodies).
  * Download the signed URLs directly from the HuggingFace CDN with curl
    (HTTP/2) using a thread pool.
  * Retry any failures in subsequent rounds.

Requires the repo cloned into local_dir with GIT_LFS_SKIP_SMUDGE=1.
"""
import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time

LOCK = threading.Lock()
STATE = {
    "fetched": 0, "dl_done": 0, "dl_bytes": 0, "total_files": 0, "total_bytes": 0,
    "batch_ok": 0, "batch_err": 0, "dl_err": 0, "t0": time.time(),
}
TLS = threading.local()
# conda-forge curl 8.8 in the habitat3 env stalls on TLS to hf-mirror; the
# base anaconda curl 8.7 works reliably, so prefer it when present.
_BASE_CURL = "/home2/jiaodian/anaconda3/bin/curl"
CURL = os.environ.get("CURL_BIN") or (_BASE_CURL if os.path.exists(_BASE_CURL) else "curl")


def log(msg):
    with LOCK:
        print(msg, flush=True)


def missing_files(files, local_dir):
    out = []
    for f in files:
        dst = os.path.join(local_dir, f["name"])
        if not (os.path.isfile(dst) and os.path.getsize(dst) == f["size"]):
            out.append(f)
    return out


def make_batches(files, max_body=500000, max_files=1000):
    batches, cur = [], []
    for f in files:
        if cur and len(cur) >= max_files:
            batches.append(cur)
            cur = []
        cur.append(f)
    if cur:
        batches.append(cur)
    return batches


def post_batch(repo, objs, tag, endpoint):
    url = f"{endpoint}/datasets/{repo}.git/info/lfs/objects/batch"
    body = {"operation": "download", "transfers": ["basic"], "objects": objs}
    tid = threading.get_ident()
    body_path = f"/tmp/lfs_body_{os.getpid()}_{tid}.json"
    hdr_path = f"/tmp/lfs_hdr_{os.getpid()}_{tid}.txt"
    with open(body_path, "w") as fh:
        fh.write(json.dumps(body, separators=(",", ":")))
    try:
        for attempt in range(8):
            r = subprocess.run(
                [
                    CURL, "-sS", "--http2", "--max-time", "60",
                    "-D", hdr_path, "-w", "\n%{http_code}",
                    "-H", "Accept: application/vnd.git-lfs+json",
                    "-H", "Content-Type: application/vnd.git-lfs+json",
                    "-d", f"@{body_path}", url,
                ],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
            out = r.stdout.decode(errors="replace")
            payload, _, code = out.rpartition("\n")
            if code == "200":
                try:
                    return json.loads(payload), None
                except Exception as e:
                    err = f"json: {e}"
            else:
                err = f"code={code} rc={r.returncode}"
            wait = min(3 * (attempt + 1), 20)
            if code == "429":
                try:
                    hdrs = open(hdr_path, errors="ignore").read().lower()
                    for line in hdrs.splitlines():
                        if line.startswith("retry-after:"):
                            wait = min(float(line.split(":", 1)[1].strip()), 300)
                except Exception:
                    pass
            time.sleep(wait)
        return None, err
    finally:
        for p in (body_path, hdr_path):
            try:
                os.remove(p)
            except OSError:
                pass


def normalize_href(href, endpoint):
    # hf-mirror.net wraps CDN links as <endpoint>/_cdn/<real url>; the
    # signature is valid on the real CDN so strip the wrapper to download
    # directly.
    marker = "/_cdn/"
    if marker in href:
        return "https://" + href.split(marker, 1)[1]
    return href


def download_one(f, href, local_dir):
    dst = os.path.join(local_dir, f["name"])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + f".{os.getpid()}_{threading.get_ident()}.part"
    try:
        if os.path.exists(tmp):
            os.remove(tmp)
        r = subprocess.run(
            [
                CURL, "-sS", "--http2", "--fail", "-m", "600", "--connect-timeout", "20",
                "--retry", "2", "--retry-delay", "1", "-o", tmp, href,
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if r.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) == f["size"]:
            os.replace(tmp, dst)
            return True
    except Exception:
        pass
    try:
        if os.path.exists(tmp):
            os.remove(tmp)
    except OSError:
        pass
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--local-dir", required=True)
    ap.add_argument("--endpoint", default="https://hf-mirror.net")
    ap.add_argument("--batch-workers", type=int, default=4)
    ap.add_argument("--download-workers", type=int, default=128)
    ap.add_argument("--rounds", type=int, default=4)
    args = ap.parse_args()

    local_dir = os.path.abspath(args.local_dir)
    out = subprocess.check_output(
        ["git", "-C", local_dir, "lfs", "ls-files", "--json"], text=True
    )
    files = [f for f in json.loads(out)["files"] if f.get("size", 0) > 0]
    # several paths can share the same LFS object (identical content), so map
    # an oid to every file dict using it
    by_oid = {}
    for f in files:
        by_oid.setdefault(f["oid"], []).append(f)
    total_bytes = sum(f["size"] for f in files)
    STATE["total_files"] = len(files)
    STATE["total_bytes"] = total_bytes
    STATE["t0"] = time.time()
    log(f"repo={args.repo} files={len(files)} total={total_bytes/1e9:.2f} GB")

    for rnd in range(1, args.rounds + 1):
        todo = missing_files(files, local_dir)
        todo_bytes = sum(f["size"] for f in todo)
        log(f"=== round {rnd}: todo={len(todo)} files, {todo_bytes/1e9:.2f} GB")
        if not todo:
            break
        batches = make_batches(todo)
        log(f"built {len(batches)} batches (avg {len(todo)/max(len(batches),1):.1f} files)")
        bq = queue.Queue()
        for i, b in enumerate(batches):
            bq.put((i, b))
        dq = queue.Queue()
        retry_files = []
        retry_lock = threading.Lock()
        progs_lock = threading.Lock()
        last_report = [time.time()]

        def producer():
            while True:
                try:
                    idx, batch = bq.get_nowait()
                except queue.Empty:
                    return
                req_by_oid = {}
                for f in batch:
                    req_by_oid.setdefault(f["oid"], []).append(f)
                objs = [{"oid": oid, "size": fs[0]["size"]} for oid, fs in req_by_oid.items()]
                resp, err = post_batch(args.repo, objs, idx, args.endpoint)
                if resp is None:
                    with retry_lock:
                        retry_files.extend(batch)
                    with LOCK:
                        STATE["batch_err"] += 1
                    log(f"batch {idx} failed: {err}")
                    continue
                got = 0
                seen_oids = set()
                for o in resp.get("objects", []):
                    oid = o["oid"]
                    if oid in seen_oids:
                        continue
                    seen_oids.add(oid)
                    fs = req_by_oid.get(oid, [])
                    act = (o.get("actions") or {}).get("download")
                    if fs and act and act.get("href"):
                        href = normalize_href(act["href"], args.endpoint)
                        for f in fs:
                            dq.put((f, href))
                            got += 1
                    else:
                        with retry_lock:
                            retry_files.extend(fs)
                with LOCK:
                    STATE["batch_ok"] += 1
                    STATE["fetched"] += got
                if got < len(batch):
                    missing_paths = set()
                    for o in resp.get("objects", []):
                        if not (o.get("actions") or {}).get("download"):
                            missing_paths.update(f["name"] for f in req_by_oid.get(o["oid"], []))
                    with retry_lock:
                        retry_files.extend(f for f in batch if f["name"] in missing_paths)

        def consumer():
            while True:
                item = dq.get()
                if item is None:
                    dq.task_done()
                    return
                f, href = item
                try:
                    ok = download_one(f, href, local_dir)
                except Exception:
                    ok = False
                if ok:
                    with LOCK:
                        STATE["dl_done"] += 1
                        STATE["dl_bytes"] += f["size"]
                        d = STATE["dl_done"]
                        now = time.time()
                        if now - last_report[0] >= 15 or d % 500 == 0:
                            last_report[0] = now
                            dt = now - STATE["t0"]
                            print(
                                f"[{d}/{STATE['total_files']}] {STATE['dl_bytes']/1e9:.2f}/"
                                f"{STATE['total_bytes']/1e9:.2f} GB avg="
                                f"{STATE['dl_bytes']/1e6/max(dt,1):.1f} MB/s "
                                f"batches_ok={STATE['batch_ok']} berr={STATE['batch_err']} "
                                f"derr={STATE['dl_err']} q={dq.qsize()} elapsed={dt:.0f}s",
                                flush=True,
                            )
                else:
                    with LOCK:
                        STATE["dl_err"] += 1
                    with retry_lock:
                        retry_files.append(f)
                dq.task_done()

        prods = [threading.Thread(target=producer, daemon=True) for _ in range(args.batch_workers)]
        cons = [threading.Thread(target=consumer, daemon=True) for _ in range(args.download_workers)]
        for t in cons:
            t.start()
        for t in prods:
            t.start()
        for t in prods:
            t.join()
        for _ in cons:
            dq.put(None)
        for t in cons:
            t.join()
        got = total_bytes - sum(f["size"] for f in missing_files(files, local_dir))
        log(
            f"round {rnd} done: have {got/1e9:.2f}/{total_bytes/1e9:.2f} GB "
            f"retry={len(retry_files)} berr={STATE['batch_err']} derr={STATE['dl_err']} "
            f"elapsed={time.time()-STATE['t0']:.0f}s"
        )

    still = missing_files(files, local_dir)
    if still:
        log(f"FAILED {len(still)} files ({sum(f['size'] for f in still)/1e6:.1f} MB): "
            f"{[f['name'] for f in still[:15]]}")
        sys.exit(1)
    log(f"ALL DONE in {time.time()-STATE['t0']:.0f}s")


if __name__ == "__main__":
    main()
