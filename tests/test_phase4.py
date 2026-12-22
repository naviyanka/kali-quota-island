import os
import tempfile
import unittest
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.pop("QT_QPA_PLATFORMTHEME", None)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from island.config import Config, load
from island.herdr import Agent, Session
from island.live import now, missing
from island.providers import MockProvider, Quota
from island.window import Island


class Persistence(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"test.json"

    def test_private(self):
        load(self.path)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_validation(self):
        for data in ({"show_codex":1}, {"claude_color":"red;"}, {"thresholds":[100,80,90]},
                     {"show_claude":False,"show_codex":False}, {"cooldown":-1}):
            with self.assertRaises(ValueError):
                Config(**data)

    def test_instance(self):
        from island.config import instance
        lock = instance(self.path)
        self.assertIsNone(instance(self.path))
        lock.close()
        instance(self.path).close()

    def test_alerts(self):
        from island.alerts import Alerts
        messages = []
        cfg = Config()
        at = now()
        q = Quota("Codex",True,81,50,at+timedelta(minutes=5),None,at,"Live")
        for _ in range(2):
            a = Alerts(self.path,messages.append)
            a.quotas(cfg,[q],at)
        self.assertEqual(len(messages),1)
        for n in (90,100):
            a.quotas(cfg,[replace(q,session=n,stale=True)],at)
            a.quotas(cfg,[replace(q,session=n)],at)
        self.assertEqual(len(messages),3)
        a.quotas(cfg,[replace(q,session=0,session_reset=at+timedelta(hours=5),
                              last_success=at+timedelta(minutes=6))],at+timedelta(minutes=6))
        self.assertEqual(len(messages),4)
        a.quotas(cfg,[replace(q,session=0,weekly=100)],at)
        self.assertEqual(len(messages),5)

    def test_invalid_history_and_disabled_alerts(self):
        from island.alerts import Alerts
        self.path.write_text('{"Codex weekly":{"reset":"bad"}}')
        messages = []
        alerts = Alerts(self.path,messages.append)
        at = now()
        q = Quota("Codex",True,None,100,None,None,at,"Live")
        alerts.quotas(Config(notify_quota=False),[q],at)
        alerts.quotas(Config(),[replace(q,source="Demo")],at)
        self.assertFalse(messages)

    def test_agents(self):
        from island.alerts import Alerts
        messages = []
        a = Alerts(self.path,messages.append)
        agent = Agent("Claude","w1:p2","w1","Input needed")
        cfg = Config(notify_done=True)
        def activity(state):
            a.activity(cfg,[Session("private","Running",agents=(replace(agent,state=state),))],now())
        activity("Input needed")
        a = Alerts(self.path,messages.append)
        activity("Input needed")
        activity("Working")
        activity("Input needed")
        self.assertEqual(len(messages),1)
        activity("Working")
        activity("Completed")
        self.assertEqual(len(messages),2)
        self.assertNotIn("private",self.path.read_text())


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_apply(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, XDG_CONFIG_HOME=root):
            w=Island(Config(animation_ms=0), [MockProvider(n,now()) for n in ("Claude Code","Codex")])
            w.start()
            w.expand(True)
            w.settings_open(True)
            form=w.editor
            form.fields["width"].setValue(244)
            form.fields["remaining"].setChecked(True)
            form.fields["show_codex"].setChecked(False)
            form.apply()
            self.assertTrue(w.cfg.remaining)
            self.assertEqual(w.panel.visible_indices(),[0])
            self.assertEqual(w.cfg,load(Path(root)/"nvlabs-ai-island/config.json"))
            w.expand(False)
            self.assertEqual(w.width(),244)
            w.close()

    def test_recovery(self):
        from island.monitor import Monitor
        from PyQt6.QtCore import QObject
        class Host(QObject):
            def tick(self):
                pass
        class Provider:
            name="Codex"
            def refresh(self,at):
                return missing(self.name,"Offline")
        host=Host()
        m=Monitor(host,[Provider()],300)
        QTest.qWait(60)
        self.assertTrue(m.gates[0].failures)
        m.resume(600)
        QTest.qWait(60)
        self.assertEqual(m.gates[0].failures,2)
        m.receive(0,Quota("Codex",True,50,30,None,None,now(),"Live"))
        self.assertFalse(m.gates[0].failures)
        m.receive(0,missing("Codex","Sign in",False))
        self.assertIsNone(m.results[0].session)
        m.stop()
        self.assertFalse(m.timer.isActive())
