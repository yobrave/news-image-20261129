import hashlib
import json
import os
import sys

LIMIT_BYTES = 1024 * 1024
LIMIT_DIM = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(msg):
    print(json.dumps({"ok": False, "error": msg}))
    sys.exit(1)


def read_ihdr(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    if len(head) < 24 or head[:8] != PNG_MAGIC or head[12:16] != b"IHDR":
        return None
    w = int.from_bytes(head[16:20], "big")
    h = int.from_bytes(head[20:24], "big")
    return w, h


def digest_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(1 << 16)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def run():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")

    if not os.path.isfile(src):
        fail(f"missing source image: {src}")

    nbytes = os.path.getsize(src)
    if nbytes > LIMIT_BYTES:
        fail(f"image too large: {nbytes} bytes (limit {LIMIT_BYTES})")

    dims = read_ihdr(src)
    if dims is None:
        fail("not a valid PNG (bad signature or missing IHDR)")
    w, h = dims
    if w > LIMIT_DIM or h > LIMIT_DIM:
        fail(f"dimensions {w}x{h} exceed {LIMIT_DIM}x{LIMIT_DIM}")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(here, "out")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")

    with open(src, "rb") as fin, open(dst, "wb") as fout:
        while True:
            block = fin.read(1 << 16)
            if not block:
                break
            fout.write(block)

    if os.path.getsize(dst) != nbytes or digest_of(dst) != digest_of(src):
        fail("copied bytes differ from source")

    print(json.dumps({
        "ok": True,
        "source": src,
        "output": dst,
        "width": w,
        "height": h,
        "bytes": nbytes,
        "sha256": digest_of(dst),
    }))


run()
