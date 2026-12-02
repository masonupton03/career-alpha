"""Assemble the GitHub Pages artifact from an explicit allowlist.

    python scripts/build_site.py --out _site

The artifact holds the website files in site/ plus data/history.csv and
data/status.json. Raw snapshots, source code, tests and documentation are
never copied.
"""

import argparse
import shutil
import sys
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
    return sorted(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    try:
        print("\n".join(build(ROOT, parser.parse_args().out)))
    except (OSError, ValueError) as exc:
        sys.exit(f"site build failed: {exc}")
