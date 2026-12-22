import argparse
import logging
from datetime import datetime, timezone

from PyQt6.QtWidgets import QApplication

from .config import setup
from .providers import MockProvider, SCENARIOS
from .window import Island
from .live import Claude, Codex


def main():
    parser = argparse.ArgumentParser(description="NVLabs AI Island")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--scenario", choices=SCENARIOS, help="select a demo scenario")
    args = parser.parse_args()
    app = QApplication(["nvlabs-ai-island"])
    app.setApplicationName("NVLabs AI Island")
    cfg = setup()
    now = datetime.now(timezone.utc)
    demo = args.demo or args.scenario is not None
    providers = ([MockProvider(name, now, args.scenario or "normal") for name in ("Claude Code", "Codex")]
                 if demo else [Claude(cfg.refresh_seconds), Codex()])
    window = Island(cfg, providers, live=not demo)
    logging.info("%s started on %s, compositing=%s", window.mode, app.platformName(), window.alpha)
    window.start()
    result = app.exec()
    logging.info("Stopped")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
