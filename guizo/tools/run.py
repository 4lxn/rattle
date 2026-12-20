#!/usr/bin/env python3
# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Thin entry point: `python3 guizo/tools/run.py COMMAND`. The logic lives in guizo_tools."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from guizo_tools.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
