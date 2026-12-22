import argparse
import logging
from datetime import datetime, timezone

from PyQt6.QtWidgets import QApplication

from .config import setup
from .providers import MockProvider, SCENARIOS
from .window import Island


def main():
    parser = argparse.ArgumentParser(description="NVLabs AI Island · simulated usage only")
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    args = parser.parse_args()
    app = QApplication(["nvlabs-ai-island"])
    app.setApplicationName("NVLabs AI Island")
    cfg = setup()
    now = datetime.now(timezone.utc)
    window = Island(cfg, [MockProvider(name, now, args.scenario) for name in ("Claude Code", "Codex")])
    logging.info("Demo started on %s, compositing=%s", app.platformName(), window.alpha)
    window.start()
    result = app.exec()
    logging.info("Stopped")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
