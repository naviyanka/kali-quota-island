import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.pop("QT_QPA_PLATFORMTHEME", None)
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtNetwork import QLocalServer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from island.config import Config
from island.live import missing, now, codex
from island.window import Island


def sample(state="working"):
    return {"workspaces":[{"workspace_id":"w1"}], "focused_workspace_id":"w1",
            "agents":[{"pane_id":"w1:p2", "workspace_id":"w1", "agent":"codex",
                       "agent_status":state, "terminal_title":"PRIVATE"}]}


class MetadataTests(unittest.TestCase):
    def test_interval(self):
        self.assertEqual(getattr(Config(), "herdr_seconds", None), 60)

    def test_discovery(self):
        from island.herdr import discover
        rows = [{"name":"default","socket_path":"/tmp/a","running":True},
                {"name":"work","running":False}, {"name":"bad","running":"yes"}, None]
        sessions = discover({"sessions":rows})
        self.assertEqual([(s.name,s.state) for s in sessions],
                         [("default","Running"),("work","Stopped"),("bad","Unknown")])
        self.assertEqual(sessions[0].path,"/tmp/a")
        self.assertFalse(sessions[1].path)

    def test_metadata(self):
        from island.herdr import snapshot
        for raw, expected in (("idle","Idle"), ("working","Working"), ("blocked","Input needed"),
                              ("done","Completed"), ("unsupported","Unknown"), ([], "Unknown")):
            s = snapshot("default","/tmp/a",sample(raw))
            self.assertEqual((s.active,s.workspaces),("w1",1))
            self.assertEqual((s.agents[0].name,s.agents[0].state),("Codex",expected))
            self.assertNotIn("PRIVATE",repr(s))
        data = sample()
        data["agents"][0]["agent"]="claude"
        self.assertEqual(snapshot("a","/tmp/a",data).agents[0].name,"Claude")

    def test_malformed(self):
        from island.herdr import discover, snapshot
        for data in (None, [], {}, {"sessions":"no","agents":[1]}, {"agents":None}):
            self.assertEqual(discover(data),[])
            self.assertEqual(snapshot("a","/tmp/a",data).state,"Unknown")

    def test_quota(self):
        from island.dashboard import availability
        q = missing("Codex")
        self.assertEqual(availability(q),"Unknown")
        for value, expected in ((True,"Available"),(False,"Restricted"),(None,"Unknown")):
            live = codex({"ordinaryUsageAllowed":value, "rateLimits":{
                "primary":{"windowDurationMins":300,"usedPercent":10}}}, now())
            self.assertEqual(availability(live),expected)


class SocketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_events_disconnect_recovery_and_click(self):
        from island.herdr import Herdr
        class Broken:
            name="Claude Code"
            def refresh(self, at):
                raise OSError
        with tempfile.TemporaryDirectory() as tmp, patch.object(Herdr,"scan"):
            path=str(Path(tmp)/"test.sock")
            server=QLocalServer()
            self.assertTrue(server.listen(path))
            requests=[]
            sockets=[]
            def accept():
                sock=server.nextPendingConnection()
                sockets.append(sock)
                def respond():
                    msg=json.loads(bytes(sock.readLine()))
                    requests.append(msg)
                    result={"type":"subscribed"}
                    if msg["method"]=="session.snapshot":
                        result={"snapshot":sample("idle" if len(requests)>2 else "working")}
                    sock.write(json.dumps({"id":msg["id"],"result":result}).encode()+b"\n")
                sock.readyRead.connect(respond)
            server.newConnection.connect(accept)
            w=Island(Config(animation_ms=0),[Broken(),Broken()],live=True)
            self.addCleanup(w.close)
            w.start()
            w.expand(True)
            discovery={"sessions":[{"name":"default","running":True,"socket_path":path}]}
            w.herdr.apply(discovery)
            QTest.qWait(120)
            self.assertEqual(w.panel.sessions[0].agents[0].state,"Working")
            self.assertFalse(w.panel.quotas[0].available)
            self.assertEqual([r["method"] for r in requests],["session.snapshot","events.subscribe"])
            sockets[1].write(b'{"event":"pane.agent_status_changed"}\n')
            QTest.qWait(450)
            self.assertEqual(w.panel.sessions[0].agents[0].state,"Idle")
            QTest.mouseClick(w,Qt.MouseButton.LeftButton,pos=QPoint(60,318))
            QTest.qWait(100)
            self.assertEqual(requests[-1]["method"],"agent.focus")
            self.assertEqual(requests[-1]["params"],{"target":"w1:p2"})
            server.close()
            for sock in sockets:
                sock.abort()
            QTest.qWait(80)
            self.assertFalse(w.panel.sessions[0].agents)
            self.assertTrue(server.listen(path))
            w.herdr.apply(discovery)
            QTest.qWait(120)
            self.assertEqual(w.panel.sessions[0].agents[0].name,"Codex")
            w.herdr.apply({"sessions":[{"name":"default","running":False}]})
            self.assertEqual(w.panel.sessions[0].state,"Stopped")
            self.assertFalse(w.panel.sessions[0].agents)
            server.close()


class WrapperTests(unittest.TestCase):
    def test_preserve_existing_status_line(self):
        import subprocess
        import sys
        wrapper=Path("claude-with-island").resolve()
        with tempfile.TemporaryDirectory() as home:
            folder=Path(home)/".claude"
            folder.mkdir()
            settings=folder/"settings.json"
            custom='{"statusLine":{"type":"command","command":"private"}}'
            settings.write_text(custom)
            run=subprocess.run([sys.executable,str(wrapper)],cwd=home,
                               env={"HOME":home,"PATH":home}, capture_output=True,text=True)
            self.assertIn("existing status line",run.stderr)
            self.assertNotIn("private",run.stderr)
            self.assertEqual(settings.read_text(),custom)
