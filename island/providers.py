from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol


@dataclass(frozen=True)
class Quota:
    name: str
    available: bool
    session: int | float | None
    weekly: int | float | None
    session_reset: datetime | None
    weekly_reset: datetime | None
    last_success: datetime | None
    source: str
    error: str | None = None
    stale: bool = False
    authenticated: bool | None = None
    allowed: bool | None = None
    retry_after: int = 0
    extra: tuple[tuple[int | None, float, datetime | None], ...] = ()

    def __post_init__(self):
        for value in (self.session, self.weekly):
            if value is not None and (type(value) not in ((int, float) if self.source == "Live" else (int,)) or not 0 <= value <= 100):
                raise ValueError("Expected a percentage or None")
        for stamp in (self.session_reset, self.weekly_reset, self.last_success):
            if stamp is not None and (not isinstance(stamp, datetime) or stamp.utcoffset() is None):
                raise ValueError("Expected a timezone-aware timestamp")
        if not self.name or not self.source or type(self.available) is not bool or type(self.stale) is not bool:
            raise ValueError("Invalid provider metadata")


class Provider(Protocol):
    def refresh(self, now: datetime) -> Quota: ...


SCENARIOS = ("normal", "warning", "exhausted", "offline", "stale", "unknown")


class MockProvider:
    def __init__(self, name, now, scenario="normal"):
        self.name = name
        self.session, self.weekly, minutes, days = {
            "Claude Code": (72, 46, 84, 3), "Codex": (38, 21, 192, 5)
        }[name]
        self.reset = now + timedelta(minutes=minutes)
        self.week = now + timedelta(days=days)
        if scenario not in SCENARIOS:
            raise ValueError(scenario)
        self.scenario = scenario

    def refresh(self, now):
        mode = self.scenario
        if mode in ("offline", "unknown"):
            offline = mode == "offline"
            return Quota(self.name, not offline, None, None, None, None, None,
                         "Demo", "Offline" if offline else None)
        for attr, period in (("reset", timedelta(hours=5)), ("week", timedelta(days=7))):
            deadline = getattr(self, attr)
            if now >= deadline:
                setattr(self, attr, now + period - (now - deadline) % period)
        session, weekly = {"warning": (91, 83), "exhausted": (100, 100)}.get(
            mode, (self.session, self.weekly))
        stale = mode == "stale"
        return Quota(self.name, True, session, weekly, self.reset, self.week,
                     now - timedelta(hours=2) if stale else now, "Demo", stale=stale)


def countdown(deadline, now):
    if deadline is None:
        return "—"
    seconds = (deadline - now).total_seconds()
    if seconds <= 0:
        return "Due"
    from math import ceil
    hours, minutes = divmod(ceil(seconds / 60), 60)
    return f"{hours}h {minutes:02}m" if hours else f"{minutes}m"
