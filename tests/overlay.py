"""Targeted native X11 overlay check. Run on an isolated XFWM desktop."""
from dataclasses import replace
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget
from island.config import Config
from island.live import now
from island.providers import MockProvider
from island.window import Island


app = QApplication([])
other = QWidget()
other.show()
other.activateWindow()
QTest.qWait(200)
cfg = Config(position="overlay")
w = Island(cfg, [MockProvider(name, now()) for name in ("Claude Code", "Codex")])
w.start()
d = w.desktop
def check(width, height, override=True):
    QTest.qWait(310)
    obj = d.d.create_resource_object("window", int(w.winId()))
    point = d.root.translate_coords(obj, 0, 0)
    g = obj.get_geometry()
    assert bool(obj.get_attributes().override_redirect) == override
    assert (point.x, point.y, g.width, g.height) == ((1920-width)//2, 3, width, height)

check(200, 28)
assert other.isActiveWindow()
QTest.mouseClick(w, Qt.MouseButton.LeftButton)
check(360, 420)
assert w.isActiveWindow(), "Click did not activate island"
QTest.keyClick(w, Qt.Key.Key_Escape)
check(200, 28)
assert other.isActiveWindow(), "Original focus not restored"
w.expand(True)
QTest.qWait(300)
other.activateWindow()
QTest.qWait(330)
assert not w.expanded, "Deactivation did not collapse"
other.showFullScreen()
QTest.qWait(350)
assert w.isHidden()
other.showNormal()
check(200, 28)
assert w.isVisible() and other.isActiveWindow()
w.apply_config(replace(cfg,position="below"))
check(200,28,False)
w.apply_config(cfg)
check(200,28)
print("Native placement, focus, Escape, deactivation, fullscreen and mode switches passed")
w.close()
other.close()
