"""Resumable parallel HTTP Range downloader used only to bootstrap a large wheel.

Usage: python download_file_parallel.py URL DEST EXPECTED_BYTES [WORKERS]
Not part of the modeling pipeline; provided for transparency about setup.
"""
from __future__ import annotations
import concurrent.futures as cf
import hashlib
import os, sys, threading, time, urllib.request
from pathlib import Path

CHUNK = 16 << 20  # 16 MiB


def main():
    url, dest, expected, workers = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 64
    root = dest.parent / (dest.name + '.parts')
    root.mkdir(parents=True, exist_ok=True)
    chunks = [(i, i*CHUNK, min((i+1)*CHUNK, expected)-1) for i in range((expected+CHUNK-1)//CHUNK)]
    lock = threading.Lock(); done = 0; started = time.time(); nbytes = 0

    def fetch(ch):
        i, a, b = ch
        out = root / f'{i:05d}.part'
        want = b-a+1
        if out.exists() and out.stat().st_size == want:
            return want
        for attempt in range(8):
            try:
                req = urllib.request.Request(url, headers={'Range': f'bytes={a}-{b}', 'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=180) as r:
                    if r.status != 206:
                        raise IOError(f'expected 206 got {r.status}')
                    data = r.read()
                if len(data) != want:
                    raise IOError(f'short chunk {i}: {len(data)}/{want}')
                tmp = out.with_suffix('.tmp'); tmp.write_bytes(data); tmp.replace(out)
                return want
            except Exception as e:
                if attempt == 7: raise
                time.sleep(min(30, 2*(2**attempt)))
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(fetch, ch): ch for ch in chunks}
        for fut in cf.as_completed(futs):
            n = fut.result()
            with lock:
                done += 1; nbytes += n
                if done % 5 == 0 or done == len(chunks):
                    dt = time.time()-started
                    print(f'{done}/{len(chunks)} chunks, {nbytes/1048576:.0f} MiB, {nbytes/1048576/dt:.2f} MiB/s', flush=True)
    print('assembling', flush=True)
    h = hashlib.sha256()
    with open(dest, 'wb') as f:
        for i, _, _ in chunks:
            p = root / f'{i:05d}.part'
            with open(p, 'rb') as g:
                while True:
                    b = g.read(8 << 20)
                    if not b: break
                    f.write(b); h.update(b)
    print('sha256', h.hexdigest(), 'bytes', dest.stat().st_size, flush=True)
    if dest.stat().st_size != expected: raise SystemExit('size mismatch')

if __name__ == '__main__':
    main()
