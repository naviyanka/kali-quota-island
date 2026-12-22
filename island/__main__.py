import argparse
import logging
import os
import signal
import socket
from PyQt6.QtCore import QSocketNotifier
from datetime import datetime, timezone

from PyQt6.QtWidgets import QApplication

from .config import setup, folder, instance
from .alerts import Alerts
from .providers import MockProvider, SCENARIOS
from .window import Island
from .live import Claude, Codex


def main():
    parser = argparse.ArgumentParser(description="Kali Quota Island")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--scenario", choices=SCENARIOS, help="select a demo scenario")
    args = parser.parse_args()
    os.umask(0o077)
    lock = instance(folder("STATE")/"island.lock")
    if lock is None:
        print("Kali Quota Island is already running.")
        return 0
    app = QApplication(["kali-quota-island"])
    app.setApplicationName("Kali Quota Island")
    reader, writer = socket.socketpair()
    writer.setblocking(False)
    signal.set_wakeup_fd(writer.fileno())
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: None)
    shutdown = QSocketNotifier(reader.fileno(), QSocketNotifier.Type.Read)
    shutdown.activated.connect(lambda *_: app.quit())
    cfg = setup()
    now = datetime.now(timezone.utc)
    demo = args.demo or args.scenario is not None
    providers = ([MockProvider(name, now, args.scenario or "normal") for name in ("Claude Code", "Codex")]
                 if demo else [Claude(cfg.refresh_seconds), Codex()])
    window = Island(cfg, providers, live=not demo)
    if not demo:
        window.alerts = Alerts(folder("STATE")/"notifications.json")
    logging.info("%s started on %s, compositing=%s", window.mode, app.platformName(), window.alpha)
    window.start()
    result = app.exec()
    signal.set_wakeup_fd(-1)
    shutdown.setEnabled(False)
    reader.close()
    writer.close()
    lock.close()
    logging.info("Stopped")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
