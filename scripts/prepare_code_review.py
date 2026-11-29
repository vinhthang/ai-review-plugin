#!/usr/bin/env python3
"""Forwarding entrypoint to skills/code-review/scripts/prepare_code_review.py."""

from __future__ import annotations

import runpy
from pathlib import Path

TARGET_SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "code-review" / "scripts" / "prepare_code_review.py"


if __name__ == "__main__":
    runpy.run_path(str(TARGET_SCRIPT), run_name="__main__")
