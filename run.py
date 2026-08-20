#!/usr/bin/env python3
"""Launcher — works without pip install -e ."""
from __future__ import annotations
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from agent_in_a_box.main import main

if __name__ == "__main__":
    main()
