"""Each provider has one in-flight request and its own retry schedule."""
from dataclasses import dataclass, replace
from math import ceil
from time import monotonic

from PyQt6.QtCore import Qt, QObject, QRunnable, QThreadPool, QTimer, pyqtSignal

from .live import missing, now


@dataclass
class Gate:
    interval: int
    busy: bool = False
    due: float = 0
    earliest: float = 0
    failures: int = 0

    def begin(self, t, manual=False):
        if self.busy or t < (self.earliest if manual else self.due):
            return False
        self.busy = True
        return True

    def finish(self, t, q):
        self.busy = False
        if q.available or (q.name == "Claude Code" and q.authenticated and q.error == "Unavailable"):
            self.failures = 0
            self.earliest = t+30
            self.due = t+self.interval
        else:
            delay = min(max(self.interval, 3600), self.interval * 2**min(self.failures, 12))
            self.failures += 1
            self.due = self.earliest = t+max(30, delay, q.retry_after)


def current(q, at, interval):
    if not q.last_success:
        return q
    age = (at-q.last_success).total_seconds()
    if age >= 3600:
        return missing(q.name, q.error or "Unavailable", q.authenticated)
    if q.session_reset and at >= q.session_reset:
        q = replace(q, session=None, session_reset=None)
    if q.weekly_reset and at >= q.weekly_reset:
        q = replace(q, weekly=None, weekly_reset=None)
    extra = tuple(item for item in q.extra if not item[2] or item[2] > at)
    valid = q.session is not None or q.weekly is not None or bool(extra)
    return replace(q, extra=extra, available=valid, stale=q.stale or age > interval,
                   error=q.error if valid else q.error or "Unavailable")


class Fetch(QRunnable):
    def __init__(self, index, provider, done):
        super().__init__()
        self.index, self.provider, self.done = index, provider, done

    def run(self):
        try:
            result = self.provider.refresh(now())
        except Exception:
            # Exceptions from third-party tools can contain account data.
            result = missing(self.provider.name)
        self.done.emit(self.index, result)


class Monitor(QObject):
    done = pyqtSignal(int, object)

    def __init__(self, parent, providers, interval):
        super().__init__(parent)
        self.providers = providers
        self.stopped = False
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(2)
        self.interval = max(30, interval)
        self.gates = [Gate(self.interval) for p in providers]
        self.results = [missing(p.name, "Checking") for p in providers]
        self.done.connect(self.receive)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.poll)
        self.poll()

    def button(self):
        if any(not g.busy and monotonic() >= g.earliest for g in self.gates):
            return "↻  Refresh"
        if any(g.busy for g in self.gates):
            return "Checking…"
        wait = max(1, ceil(min(g.earliest for g in self.gates)-monotonic()))
        return f"Wait {wait}s" if wait < 60 else "Backoff"

    def poll(self, manual=False):
        if self.stopped:
            return
        for i, gate in enumerate(self.gates):
            if gate.begin(monotonic(), manual):
                self.pool.start(Fetch(i, self.providers[i], self.done))
        self.schedule()

    def schedule(self):
        due = [gate.due for gate in self.gates if not gate.busy]
        if due:
            self.timer.start(min(86400000, max(1, ceil((min(due)-monotonic())*1000))))
        else:
            self.timer.stop()

    def receive(self, index, q):
        if self.stopped:
            return
        self.gates[index].finish(monotonic(), q)
        previous = self.results[index]
        if previous.last_success and q.error in ("Offline", "Rate limited"):
            q = replace(previous, stale=True, error=q.error, retry_after=q.retry_after,
                        authenticated=q.authenticated, allowed=None)
        self.results[index] = q
        self.schedule()
        self.parent().tick()

    def configure(self, interval):
        self.interval = max(30, interval)
        for gate, provider in zip(self.gates, self.providers):
            if not gate.failures and not gate.busy:
                gate.due += self.interval - gate.interval
            gate.interval = self.interval
            if hasattr(provider, "interval"):
                provider.interval = self.interval
        self.schedule()

    def resume(self, slept):
        for gate in self.gates:
            gate.due -= slept
            gate.earliest -= slept
        self.poll()

    def stop(self):
        self.stopped = True
        self.timer.stop()
        self.pool.clear()
        for provider in self.providers:
            if hasattr(provider, "cancel"):
                provider.cancel()
        self.pool.waitForDone()
