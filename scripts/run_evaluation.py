"""Run from the checkout or an installed package; does not start an HTTP server."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_judge.evaluation.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
