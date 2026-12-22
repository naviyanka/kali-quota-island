"""Exercise native activation changes on the private X server."""
from datetime import datetime, timezone
from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtTest import QTest
from island.config import Config
from island.providers import MockProvider
from island.window import Island

app = QApplication([])
other = QWidget()
other.show()
other.activateWindow()
QTest.qWait(300)
island = Island(Config(hover=False), [MockProvider(n, datetime.now(timezone.utc)) for n in ("Claude Code", "Codex")])
island.start()
QTest.qWait(300)
assert other.isActiveWindow(), "Startup took focus"
island.expand(True)
QTest.qWait(350)
assert island.isActiveWindow()
other.activateWindow()
QTest.qWait(350)
assert not island.expanded, "Deactivation did not collapse"
other.showFullScreen()
QTest.qWait(500)
assert island.isHidden(), "Island visible over fullscreen"
other.showNormal()
QTest.qWait(500)
assert island.isVisible() and other.isActiveWindow(), "Fullscreen recovery failed"
print("Startup focus, deactivation and fullscreen recovery passed")
island.close()
other.close()
