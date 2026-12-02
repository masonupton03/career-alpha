"""Assemble the GitHub Pages artifact from an explicit allowlist.

    python scripts/build_site.py --out _site            # build
    python scripts/build_site.py --serve 8000           # build and preview locally

The artifact holds the website files in site/ plus data/history.csv and
data/status.json. Raw snapshots, source code, tests and documentation are
never copied.
"""

import argparse
import functools
import hashlib
import http.server
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB_SUFFIXES = {".html", ".css", ".js", ".webmanifest", ".json", ".png", ".svg", ".ico"}
DATA_FILES = ("data/history.csv", "data/status.json")


def build(root, out):
    """Return the relative paths written to `out`."""
    root, out = Path(root), Path(out)
    site = root / "site"
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty")
    files = {}
    for path in sorted(site.rglob("*")):
        relative = path.relative_to(site)
        if any(part.startswith(".") for part in relative.parts) or path.is_dir():
            continue
        if path.is_symlink() or path.suffix.lower() not in WEB_SUFFIXES:
            raise ValueError(f"not a publishable website file: site/{relative}")
        files[relative.as_posix()] = path
    if "index.html" not in files:
        raise ValueError("site/index.html is missing")
    for name in DATA_FILES:
        if name in files:
            raise ValueError(f"site/{name} would shadow pipeline data")
        files[name] = root / name
    for name, source in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    stamp_worker(out, sorted(n for n in files if n not in DATA_FILES))
    return sorted(files)


def stamp_worker(out, shell):
    """Give the service worker its file list and a version that changes with their contents."""
    worker = out / "sw.js"
    if not worker.exists():
        return
    digest = hashlib.sha256()
    for name in shell:
        digest.update(name.encode() + b"\0" + (out / name).read_bytes() + b"\0")
    listed = [n for n in shell if n != "sw.js"]
    text = worker.read_text(encoding="utf-8")
    text = text.replace('"__VERSION__"', json.dumps(digest.hexdigest()[:12])).replace("__FILES__", json.dumps(listed))
    worker.write_text(text, encoding="utf-8")


def serve(port):
    with tempfile.TemporaryDirectory() as folder:
        build(ROOT, folder)
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=folder)
        with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
            print(f"Preview at http://127.0.0.1:{port}/  (Ctrl-C to stop)")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--out", type=Path)
    target.add_argument("--serve", type=int, metavar="PORT")
    args = parser.parse_args()
    try:
        if args.serve:
            serve(args.serve)
        else:
            print("\n".join(build(ROOT, args.out)))
    except (OSError, ValueError) as exc:
        sys.exit(f"site build failed: {exc}")
