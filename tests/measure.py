"""Run with the same Qt backend as the desired measurement."""
import time
import os
from datetime import datetime, timezone

from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from island.config import Config
from island.providers import MockProvider
from island.window import Island


def rss():
    with open("/proc/self/status") as f:
        return int(next(line.split()[1] for line in f if line.startswith("VmRSS:")))


def idle():
    begin = time.monotonic()
    cpu = time.process_time()
    from PyQt6.QtCore import QEventLoop, QTimer
    loop = QEventLoop()
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    elapsed = time.monotonic() - begin
    print(f"idle {elapsed:.2f}s, CPU {(time.process_time()-cpu)*100/elapsed:.3f}% one core, RSS {rss()} KiB")


app = QApplication([])
window = Island(Config(), [MockProvider(n, datetime.now(timezone.utc)) for n in ("Claude Code", "Codex")])
window.start()
QTest.qWait(500)
print(app.platformName(), "composited", window.alpha)
idle()
window.expand(True)
QTest.qWait(550)
idle()
window.expand(False)
QTest.qWait(300)
for i in range(1, int(os.getenv("CYCLES", "50"))+1):
    for state in (True, False):
        window.expand(state)
        QTest.qWait(265)
        assert window.fraction == float(state)
    if i % 10 == 0:
        print(i, "cycles, RSS KiB", rss())
window.close()
