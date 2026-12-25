#!/usr/bin/env python3
"""Compatibility entry point. The implementation lives in bin/plot_table.py."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "bin/plot_table.py"), run_name="__main__"
    )
