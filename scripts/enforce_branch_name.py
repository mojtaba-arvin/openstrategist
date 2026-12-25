#!/usr/bin/env python3
"""Read-only wrapper for the repository branch-name validator."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.check_branch_name import main as check_branch_name_main


def main() -> int:
    if len(sys.argv) == 1:
        branch = os.environ.get("GITHUB_REF_NAME") or os.environ.get("GITHUB_HEAD_REF")
        if branch:
            sys.argv.append(branch)
    return check_branch_name_main()


if __name__ == "__main__":
    raise SystemExit(main())
