"""Deduplicate transitions without persisting CLI output or session names."""
import hashlib
import json
import logging

from PyQt6.QtCore import QProcess
from .config import write_json


def notify(message):
    ok, _ = QProcess.startDetached("notify-send", ["--app-name=Kali Quota Island",
                                  "--", "Kali Quota Island", message])
    if not ok:
        logging.warning("Desktop notifications unavailable")


class Alerts:
    def __init__(self, path, send=notify):
        self.path, self.send = path, send
        try:
            data = json.loads(path.read_text())
            self.state = {k:v for k,v in data.items() if isinstance(v, dict) and all(
                isinstance(x,str) if field == "state" else type(x) in (int,float)
                for field,x in v.items())}
        except (OSError, ValueError, AttributeError):
            self.state = {}
        self.saved = self.state.copy()

    def commit(self):
        if self.saved != self.state:
            try:
                write_json(self.path,self.state)
                self.saved = self.state.copy()
            except OSError:
                logging.warning("Unable to save notification state")

    def quotas(self, cfg, quotas, at):
        for q in quotas:
            if q.source != "Live" or not q.available or q.error or q.stale or not q.last_success:
                continue
            for kind, used, end in (("5-hour", q.session, q.session_reset),
                                    ("weekly", q.weekly, q.weekly_reset)):
                if used is None or (end and end <= at):
                    continue
                key = f"{q.name} {kind}"
                old = self.state.get(key, {})
                last = old.get("sent", 0)
                reset = old.get("reset", 0)
                rolled = bool(reset and reset <= q.last_success.timestamp())
                high = 0 if rolled else old.get("level",0)
                level = max((n for n in cfg.thresholds if used >= n), default=0)
                if rolled and old.get("full") and used < 100 and q.allowed is not False and cfg.notify_reset:
                    self.send(f"{key} quota restored after reset.")
                if level > high and cfg.notify_quota and (
                        rolled or high or at.timestamp()-last >= cfg.cooldown):
                    self.send(f"{key} usage reached {used:g}%.")
                    last = at.timestamp()
                self.state[key] = dict(level=max(level,high) if end else level,
                                       full=int(used == 100), reset=end.timestamp() if end else 0, sent=last)
        self.commit()

    def activity(self, cfg, sessions, at):
        for session in sessions:
            for agent in session.agents:
                if agent.state == "Unknown":
                    continue
                identity = (session.name,agent.pane,agent.name)
                key = "agent:"+hashlib.sha256(repr(identity).encode()).hexdigest()
                old = self.state.get(key,{})
                if old.get("state") == agent.state:
                    continue
                item = dict(old, state=agent.state, changed=at.timestamp())
                wanted = ((agent.state == "Input needed" and cfg.notify_input) or
                          (agent.state == "Completed" and cfg.notify_done and old.get("state") == "Working"))
                if wanted and at.timestamp()-old.get(agent.state,0) >= cfg.cooldown:
                    self.send(f"{agent.name} · {agent.state}")
                    item[agent.state] = at.timestamp()
                self.state[key] = item
        self.state = {k:v for k,v in self.state.items() if not k.startswith("agent:")
                      or at.timestamp()-v.get("changed",0) < 30*86400}
        self.commit()
