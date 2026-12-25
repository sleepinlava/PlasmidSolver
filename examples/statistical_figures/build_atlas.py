#!/usr/bin/env python3
"""Reproduce the 23-figure synthetic atlas outside the source tree."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().with_name("atlas")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", required=True, type=Path)
    parser.add_argument("--previous", type=Path, help="Optional directory of 01.png through 17.png")
    parser.add_argument(
        "--figures-only", action="store_true", help="Skip the Chinese book and gallery"
    )
    args = parser.parse_args()
    out = args.outdir.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error("Choose an empty directory to keep the example separate from run results.")
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE / "fixtures", out / "data")
    for name in ("original.json", "references.json", "branches.tsv"):
        shutil.copyfile(SOURCE / name, out / name)
    if args.previous:
        (out / "previous").mkdir()
        for n in range(1, 18):
            path = args.previous / f"{n:02d}.png"
            shutil.copyfile(path, out / "previous" / path.name)
    (out / "source").mkdir()
    subprocess.run(["Rscript", SOURCE / "dispersion.R"], cwd=out, check=True)
    steps = ["draw.py"]
    if not args.figures_only:
        steps += ["publish.py", "gallery.py", "verify.py"]
    for name in steps:
        subprocess.run([sys.executable, SOURCE / name], cwd=out, check=True)
    print("Synthetic figures written to", out)


if __name__ == "__main__":
    main()
