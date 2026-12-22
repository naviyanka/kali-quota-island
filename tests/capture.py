"""Save only local QWidget pixels on an offscreen platform."""
from datetime import datetime, timezone
from pathlib import Path
from PyQt6.QtWidgets import QApplication

from island.config import Config
from island.providers import MockProvider, SCENARIOS
from island.window import Island

app = QApplication([])
assert app.platformName() == "offscreen"
out = Path("screenshots")
out.mkdir(exist_ok=True)
for mode in SCENARIOS:
    providers = [MockProvider(name, datetime.now(timezone.utc), mode) for name in ("Claude Code", "Codex")]
    window = Island(Config(animation_ms=0), providers)
    window.start()
    if mode == "normal":
        assert window.grab().save(str(out / "collapsed.png"))
    window.expand(True)
    assert window.grab().save(str(out / ("expanded.png" if mode == "normal" else mode + ".png")))
    if mode == "normal":
        window.cfg = Config()
        window.settings_open(True)
        assert window.grab().save(str(out / "settings.png"))
    window.close()
