import os
import threading
import time
import unittest
from unittest.mock import patch
from datetime import timedelta

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.pop("QT_QPA_PLATFORMTHEME", None)
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from island.config import Config
from island.dashboard import percent
from island.live import missing, now, codex
from island.window import Island


class MonitorTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(percent(None), "N/A")

    def test_backoff(self):
        from island.monitor import Gate
        gate = Gate(300)
        self.assertTrue(gate.begin(0))
        self.assertFalse(gate.begin(1, True))
        gate.finish(1, missing("Codex", "Rate limited", retry=701))
        self.assertFalse(gate.begin(701, True))
        self.assertTrue(gate.begin(702))
        gate.finish(703, missing("Codex", "Offline"))
        self.assertFalse(gate.begin(1302, True))
        self.assertTrue(gate.begin(1303))
        gate.finish(1304, codex({"rateLimits":{"primary":{"windowDurationMins":300,"usedPercent":0}}}, now()))
        self.assertFalse(gate.begin(1333, True))
        self.assertTrue(gate.begin(1334, True))

    def test_expiry(self):
        from island.monitor import current
        at = now()
        q = codex({"rateLimits":{"primary":{"windowDurationMins":300,"usedPercent":32,
                                           "resetsAt":at.timestamp()+40}}}, at)
        self.assertTrue(current(q, at+timedelta(seconds=31), 30).stale)
        self.assertIsNone(current(q, at+timedelta(seconds=41), 30).session)
        self.assertFalse(current(q, at+timedelta(hours=2), 300).available)

    def test_background_independence(self):
        self.app = QApplication.instance() or QApplication([])
        release = threading.Event()
        class Slow:
            name = "Claude Code"
            def refresh(self, at):
                release.wait(2)
                raise ValueError("SECRET")
        class Fast:
            name = "Codex"
            calls = 0
            def refresh(self, at):
                self.calls += 1
                return codex({"rateLimits":{"primary":{"windowDurationMins":300,"usedPercent":23}}}, now())
        fast = Fast()
        start = time.monotonic()
        with patch("island.herdr.Herdr.scan"):
            w = Island(Config(animation_ms=0), [Slow(), fast], live=True)
        self.addCleanup(w.close)
        w.start()
        w.expand(True)
        QTest.qWait(150)
        self.assertLess(time.monotonic()-start, 1)
        self.assertEqual(w.panel.quotas[1].session, 23)
        self.assertTrue(w.panel.isVisible())
        release.set()
        QTest.qWait(100)
        w.refresh()
        self.assertEqual(fast.calls, 1)
        self.assertEqual(w.panel.quotas[0].error, "Unavailable")
        self.assertNotIn("SECRET", w.toolTip())
        self.assertIsNotNone(w.panel.updated)
