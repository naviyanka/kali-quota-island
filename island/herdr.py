"""Local Herdr metadata only. The sole write action is an explicit agent click."""
import json
import os
import socket
import struct
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, pyqtSignal
from PyQt6.QtNetwork import QLocalSocket

STATES = {"working": "Working", "idle": "Idle", "done": "Completed", "blocked": "Input needed"}
EVENTS = ("workspace.created", "workspace.focused", "workspace.closed", "pane.agent_detected",
          "pane.closed", "pane.moved", "pane.exited")
LIMIT = 4 * 1024 * 1024


@dataclass(frozen=True)
class Agent:
    name: str
    pane: str
    workspace: str
    state: str


@dataclass(frozen=True)
class Session:
    name: str
    state: str
    path: str = ""
    active: str = "Unknown"
    workspaces: int | None = None
    agents: tuple[Agent, ...] = ()


def field(row, key):
    value = row.get(key) if isinstance(row, dict) else None
    return value if isinstance(value, str) and value.isprintable() else ""


def discover(body):
    rows = body.get("sessions") if isinstance(body, dict) else None
    sessions = []
    for row in rows if isinstance(rows, list) else ():
        name = field(row, "name")
        if not name:
            continue
        running = row.get("running")
        path = field(row, "socket_path")
        if running is True and Path(path).is_absolute():
            sessions.append(Session(name, "Running", path))
        else:
            sessions.append(Session(name, "Stopped" if running is False else "Unknown"))
    return sessions


def snapshot(name, path, body):
    if not isinstance(body, dict) or not all(isinstance(body.get(k), list) for k in ("workspaces", "agents")):
        return Session(name, "Unknown", path)
    spaces = {field(w, "workspace_id") for w in body["workspaces"]}
    if "" in spaces:
        return Session(name, "Unknown", path)
    agents = []
    for row in body["agents"]:
        workspace, pane = field(row, "workspace_id"), field(row, "pane_id")
        if workspace not in spaces or not pane:
            continue
        kind = {"claude":"Claude", "codex":"Codex"}.get(field(row, "agent"), "Unknown")
        state = STATES.get(field(row, "agent_status"), "Unknown")
        agents.append(Agent(kind, pane, workspace, state))
    active = field(body, "focused_workspace_id")
    return Session(name, "Running", path, active if active in spaces else "Unknown",
                   len(spaces), tuple(agents))


def decode(data):
    try:
        result = json.loads(data)
        return result if isinstance(result, dict) else {}
    except (ValueError, RecursionError):
        return {}


class Channel(QObject):
    """One socket subscription per running session, with short-lived snapshot reads."""
    def __init__(self, owner, session):
        super().__init__(owner)
        self.session = session
        self.watch = self.read = self.action = None
        self.panes = None
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.refresh)

    def close_socket(self, slot):
        sock = getattr(self, slot)
        if sock:
            setattr(self, slot, None)
            sock.abort()
            sock.deleteLater()

    def stop(self):
        self.debounce.stop()
        for slot in ("watch", "read", "action"):
            self.close_socket(slot)

    def send(self, slot, method, params):
        if getattr(self, slot):
            return
        sock = QLocalSocket(self)
        setattr(self, slot, sock)
        sock.setReadBufferSize(LIMIT+1)
        timer = QTimer(sock)
        timer.setSingleShot(True)

        def failed():
            if getattr(self, slot) is not sock:
                return
            self.close_socket(slot)
            if slot == "action":
                return
            self.panes = None
            if slot == "watch" and sock.error() != QLocalSocket.LocalSocketError.PeerClosedError:
                # A server may reject subscriptions but still support snapshots.
                return
            self.session = Session(self.session.name, "Unknown", self.session.path)
            self.parent().publish()

        def receive():
            while getattr(self, slot) is sock and sock.canReadLine():
                msg = decode(bytes(sock.readLine()))
                if slot == "watch" and "event" in msg:
                    if not self.debounce.isActive():
                        self.debounce.start(200)
                    continue
                result = msg.get("result")
                if msg.get("id") != slot or not isinstance(result, dict):
                    failed()
                    return
                timer.stop()
                if slot != "watch":
                    self.close_socket(slot)
                if slot == "read":
                    self.update(result.get("snapshot"))
                    return
            if getattr(self, slot) is sock and sock.bytesAvailable() >= LIMIT:
                failed()

        packet = json.dumps(dict(id=slot, method=method, params=params)).encode()+b"\n"
        def connected():
            try:
                with socket.fromfd(int(sock.socketDescriptor()), socket.AF_UNIX, socket.SOCK_STREAM) as peer:
                    creds = peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
                    if struct.unpack("iII", creds)[1] == os.getuid():
                        sock.write(packet)
                        return
            except OSError:
                pass
            failed()

        sock.connected.connect(connected)
        sock.readyRead.connect(receive)
        sock.errorOccurred.connect(failed)
        sock.disconnected.connect(failed)
        timer.timeout.connect(failed)
        timer.start(2500)
        sock.connectToServer(self.session.path)

    def refresh(self):
        self.send("read", "session.snapshot", {})

    def update(self, body):
        self.session = snapshot(self.session.name, self.session.path, body)
        self.parent().publish()
        panes = tuple(sorted(a.pane for a in self.session.agents))
        if self.session.state == "Running" and (panes != self.panes or not self.watch):
            self.close_socket("watch")
            self.panes = panes
            subscriptions = [{"type": kind} for kind in EVENTS]
            subscriptions.extend({"type":"pane.agent_status_changed", "pane_id":p} for p in panes)
            self.send("watch", "events.subscribe", {"subscriptions":subscriptions})

    def focus(self, agent):
        if self.watch and self.watch.state() == QLocalSocket.LocalSocketState.ConnectedState:
            if agent in self.session.agents:
                self.send("action", "agent.focus", {"target":agent.pane})


class Herdr(QObject):
    changed = pyqtSignal(list)

    def __init__(self, parent, seconds):
        super().__init__(parent)
        self.channels = {}
        self.sessions = []
        self.process = QProcess(self)
        env = QProcessEnvironment()
        for key in ("HOME", "PATH", "LANG", "XDG_CONFIG_HOME", "XDG_RUNTIME_DIR", "HERDR_CONFIG_PATH"):
            if key in os.environ:
                env.insert(key, os.environ[key])
        self.process.setProcessEnvironment(env)
        self.process.setStandardErrorFile(QProcess.nullDevice())
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(lambda: self.apply({}))
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.process.kill)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.scan)
        self.timer.start(seconds*1000)

    def scan(self):
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.timeout.start(3000)
            self.process.start("herdr", ["session", "list", "--json"])

    def finished(self, code, status):
        self.timeout.stop()
        data = bytes(self.process.readAllStandardOutput())
        self.apply(decode(data) if code == 0 else {})

    def apply(self, body):
        self.sessions = discover(body)
        paths = {s.path for s in self.sessions if s.path}
        for path in set(self.channels)-paths:
            channel = self.channels.pop(path)
            channel.stop()
            channel.deleteLater()
        for session in self.sessions:
            if session.path:
                if session.path not in self.channels:
                    self.channels[session.path] = Channel(self, session)
                self.channels[session.path].refresh()
        self.publish()

    def publish(self):
        self.changed.emit([self.channels[s.path].session if s.path else s for s in self.sessions])

    def focus(self, session, agent):
        channel = self.channels.get(session.path)
        if channel and channel.session == session:
            channel.focus(agent)

    def stop(self):
        self.timer.stop()
        self.timeout.stop()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
            self.process.waitForFinished(1000)
        self.apply({})
