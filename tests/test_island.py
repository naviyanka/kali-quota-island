import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.pop("QT_QPA_PLATFORMTHEME", None)
from PyQt6.QtCore import QPoint, QRect, Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from island.config import Config, load
from island.dashboard import status
from island.providers import MockProvider, Quota, countdown
from island.window import Island, geometry

NOW = datetime(2026, 12, 23, tzinfo=timezone.utc)


class DataTests(unittest.TestCase):
    def test_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            self.assertEqual(load(path), Config())
            self.assertTrue(path.exists())
            path.write_text('{"theme":"slate","hover":true,"position":"overlay"}')
            self.assertEqual(load(path), Config(theme="slate", hover=True, position="overlay"))
            for invalid in ('{"width":-1}', '{"refresh_seconds":false}', '{"hover":1}', '{'):
                path.write_text(invalid)
                with self.assertLogs(level="WARNING"):
                    self.assertEqual(load(path), Config())
                self.assertEqual(path.read_text(), invalid)

    def test_validation(self):
        def make(value, when=NOW):
            return Quota("Test", True, value, value, when, None, None, "Demo")
        for value in (0, 100, None):
            self.assertEqual(make(value).session, value)
        for value in (-1, 101, True, "10", 4.3):
            with self.assertRaises(ValueError):
                make(value)
        with self.assertRaises(ValueError):
            make(1, NOW.replace(tzinfo=None))

    def test_demo_and_deadlines(self):
        for name, session, weekly, minutes in (("Claude Code", 72, 46, 84), ("Codex", 38, 21, 192)):
            provider = MockProvider(name, NOW)
            data = provider.refresh(NOW)
            self.assertEqual((data.session, data.weekly), (session, weekly))
            self.assertEqual(data.session_reset, NOW + timedelta(minutes=minutes))
            self.assertEqual(provider.refresh(NOW+timedelta(minutes=1)).session_reset, data.session_reset)
            self.assertGreater(provider.refresh(data.session_reset).session_reset, data.session_reset)

    def test_states(self):
        for mode, expected in zip(("normal", "warning", "exhausted", "offline", "stale", "unknown"),
                                  ("Available", "Warning", "Exhausted", "Offline", "Stale", "Unknown")):
            data = MockProvider("Codex", NOW, mode).refresh(NOW)
            self.assertEqual(status(data, "green")[0], expected)
            self.assertEqual(data.source, "Demo")
            self.assertEqual(data.stale, mode == "stale")
            if data.stale:
                self.assertLess(data.last_success, NOW)
            if mode in ("offline", "unknown"):
                self.assertIsNone(data.session)
                self.assertIsNone(data.last_success)
                self.assertEqual(data.available, mode == "unknown")

    def test_countdown(self):
        self.assertEqual(countdown(None, NOW), "—")
        for seconds, text in ((-10, "Due"), (0, "Due"), (1, "1m"), (3599, "1h 00m"), (5040, "1h 24m")):
            self.assertEqual(countdown(NOW+timedelta(seconds=seconds), NOW), text)

    def test_geometry(self):
        screen, area = QRect(0, 0, 1920, 1080), QRect(0, 35, 1920, 1045)
        self.assertEqual(geometry(Config(), screen, area, 0), QRect(860, 38, 200, 28))
        self.assertEqual(geometry(Config(position="overlay"), screen, area, 1), QRect(780, 3, 360, 420))
        screen.translate(-1920, 240)
        area.translate(-1920, 240)
        for i in range(101):
            rect = geometry(Config(), screen, area, i/100)
            self.assertLessEqual(abs(rect.center().x()-screen.center().x()), 1)
            self.assertTrue(area.contains(rect))
        self.assertTrue(area.contains(geometry(Config(x_offset=4000), screen, area, 1)))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = Island(Config(animation_ms=18), [MockProvider(n, NOW) for n in ("Claude Code", "Codex")])
        self.window.start()
        self.addCleanup(self.window.close)

    def test_start_stop(self):
        self.assertTrue(self.window.isVisible())
        QTimer.singleShot(10, self.window.close)
        QTimer.singleShot(1000, self.app.quit)
        self.assertEqual(self.app.exec(), 0)
        self.assertFalse(self.window.isVisible())

    def test_repeated(self):
        w = self.window
        initial = w.geometry()
        for i in range(12):
            QTest.mouseClick(w, Qt.MouseButton.LeftButton)
            QTest.qWait(65)
            self.assertTrue(w.panel.isVisible())
            self.assertEqual(w.width(), 360)
            QTest.keyClick(w, Qt.Key.Key_Escape)
            QTest.qWait(65)
            self.assertEqual(w.geometry(), initial)
            self.assertFalse(w.clock.isActive())

    def test_controls(self):
        w = self.window
        w.expand(True)
        QTest.qWait(70)
        for expected in (True, False):
            QTest.mouseClick(w, Qt.MouseButton.LeftButton, pos=QPoint(322, 25))
            self.assertEqual(w.panel.settings, expected)
        before = w.panel.updated
        QTest.mouseClick(w, Qt.MouseButton.LeftButton, pos=QPoint(272, 395))
        self.assertGreater(w.panel.updated, before)
        QTest.mouseClick(w, Qt.MouseButton.LeftButton)
        self.assertFalse(w.expanded)
