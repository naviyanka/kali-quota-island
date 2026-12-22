"""Per-session Claude Code status line. Discard everything except subscription windows."""
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from island.live import now, sample_path, save_sample


def main():
    try:
        save_sample(sample_path(), json.load(sys.stdin), now())
    except (OSError, ValueError, RecursionError):
        return


if __name__ == "__main__":
    main()
