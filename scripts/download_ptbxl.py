"""Download the PTB-XL v1.0.3 metadata and 100 Hz WFDB records.

This script is intentionally restartable. Existing files with the expected size are
skipped. Only public, de-identified data are fetched from PhysioNet.
"""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import csv
import http.client
import sys
import threading
import time
import urllib.request
from pathlib import Path

RELEASE = "ptb-xl/1.0.3/"
BASE = "https://physionet-open.s3.amazonaws.com/ptb-xl/1.0.3/"
HOST = "physionet-open.s3.amazonaws.com"
META = ["LICENSE.txt", "RECORDS", "example_physionet.py",
        "ptbxl_database.csv", "ptbxl_v102_changelog.txt", "ptbxl_v103_changelog.txt",
        "scp_statements.csv"]


def fetch(url: str, dest: Path, retries: int = 5) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "LeadShift-ECG-repro/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r, open(tmp, "wb") as f:
                expected = r.headers.get("Content-Length")
                n = 0
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
                    n += len(b)
            if expected is not None and n != int(expected):
                raise IOError(f"short read {n}/{expected}")
            tmp.replace(dest)
            return
        except Exception as exc:  # network retries are recorded by caller-level logs
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (2 ** attempt))


_local = threading.local()
_ROOT: Path | None = None


def get_object(key: str, retries: int = 5) -> bytes:
    """Fetch one object over a thread-local keep-alive HTTPS connection."""
    last_exc = None
    for attempt in range(retries):
        conn = getattr(_local, "conn", None)
        if conn is None:
            conn = http.client.HTTPSConnection(HOST, timeout=90)
            _local.conn = conn
        try:
            conn.request("GET", "/" + RELEASE + key, headers={"User-Agent": "LeadShift-ECG-repro/1.0"})
            resp = conn.getresponse()
            body = resp.read()
            if resp.status != 200:
                raise IOError(f"HTTP {resp.status} for {key}")
            expected = resp.getheader("Content-Length")
            if expected is not None and len(body) != int(expected):
                raise IOError(f"short read {len(body)}/{expected} for {key}")
            return body
        except Exception as exc:
            last_exc = exc
            try:
                conn.close()
            except Exception:
                pass
            _local.conn = None
            if attempt < retries - 1:
                time.sleep(1.0 * (2 ** attempt))
    raise RuntimeError(f"failed {key}: {last_exc!r}")


def fetch_record(record: str) -> None:
    assert _ROOT is not None
    root = _ROOT
    for ext in (".dat", ".hea"):
        dest = root / (record + ext)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and (ext == ".hea" or dest.stat().st_size == 24000):
            continue
        body = get_object(record + ext)
        if ext == ".dat" and len(body) != 24000:
            raise IOError(f"unexpected .dat size {len(body)} for {record}")
        tmp = dest.with_name(dest.name + ".part")
        tmp.write_bytes(body)
        tmp.replace(dest)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("data/ptbxl"))
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--meta-only", action="store_true")
    args = ap.parse_args()
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    missing_meta = [n for n in META if not (root / n).exists()]
    if missing_meta:
        with cf.ThreadPoolExecutor(max_workers=len(missing_meta)) as pool:
            futs = {pool.submit(fetch, BASE + n, root / n): n for n in missing_meta}
            for fut in cf.as_completed(futs):
                fut.result()
                print("metadata ready:", futs[fut], flush=True)
    print("metadata ready", flush=True)
    if args.meta_only:
        return
    rels = (root / "RECORDS").read_text().splitlines()
    records = {r for r in rels if r.endswith("_lr")}
    # v1.0.3 metadata contains one LR record (ecg_id 21837) absent from RECORDS.
    with open(root / "ptbxl_database.csv", newline="", encoding="utf-8") as f:
        records.update(row["filename_lr"] for row in csv.DictReader(f))
    records = sorted(records)
    todo = [r for r in records if not ((root / (r + ".hea")).exists() and (root / (r + ".dat")).exists())]
    print(f"{len(records)} low-resolution records; {len(todo)} incomplete records", flush=True)
    global _ROOT
    _ROOT = root
    done = 0
    started = time.time()
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(fetch_record, r): r for r in todo}
        for fut in cf.as_completed(futs):
            try:
                fut.result()
            except Exception as exc:
                print("FAILED", futs[fut], repr(exc), flush=True)
                raise
            done += 1
            if done % 500 == 0 or done == len(todo):
                print(f"{done}/{len(todo)} in {time.time()-started:.1f}s", flush=True)
    print("download complete", flush=True)


if __name__ == "__main__":
    main()
