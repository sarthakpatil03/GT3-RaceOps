"""Runnable entrypoint for the APEX-01 GT3 telemetry simulator."""

import sys
from pathlib import Path

# Allow running directly via `python simulator/run_simulator.py` from repo root
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
