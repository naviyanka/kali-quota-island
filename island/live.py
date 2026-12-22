"""Subscription adapters. Never forward CLI output or exception text to logs/UI."""
import json
import os
import re
import select
import subprocess
import tempfile
import time
from dataclasses import replace
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import ceil
from pathlib import Path

from .providers import Quota


def now():
    return datetime.now(timezone.utc)


def obj(value):
    return value if isinstance(value, dict) else {}


def missing(name, error="Unavailable", auth=None, retry=0):
    return Quota(name, False, None, None, None, None, None, "Live", error,
                 authenticated=auth, retry_after=retry)


def stamp(value):
    if type(value) not in (int, float) or not 0 < value < 253402300799:
        return None
    return datetime.fromtimestamp(value, timezone.utc)


def window(value, reset, at):
    end = stamp(reset)
    if end and end <= at:
        return None, None
    if type(value) not in (int, float) or not 0 <= value <= 100:
        return None, None
    return value, end


def snapshot(name, at, session, weekly, **fields):
    available = session[0] is not None or weekly[0] is not None or bool(fields.get("extra"))
    return Quota(name, available, session[0], weekly[0], session[1], weekly[1],
                 at if available else None, "Live", None if available else "Unavailable",
                 **fields)


def codex(body, at):
    body = obj(body)
    buckets = obj(body.get("rateLimitsByLimitId"))
    main = obj(buckets.get("codex")) or obj(body.get("rateLimits"))
    selected, extra = {}, []
    for key, bucket in [(None, main), *buckets.items()]:
        if key is not None and key in ("codex", main.get("limitId")):
            continue
        for slot in ("primary", "secondary"):
            row = obj(obj(bucket).get(slot))
            mins = row.get("windowDurationMins")
            if type(mins) is not int or mins <= 0:
                mins = None
            value, end = window(row.get("usedPercent"), row.get("resetsAt"), at)
            if value is None:
                continue
            if key is None and mins in (300, 10080) and mins not in selected:
                selected[mins] = value, end
            else:
                extra.append((mins, value, end))
    allowed = body.get("ordinaryUsageAllowed")
    return snapshot("Codex", at, selected.get(300, (None, None)), selected.get(10080, (None, None)),
                    authenticated=True if main or extra else None, extra=tuple(extra),
                    allowed=allowed if type(allowed) is bool else None)


def claude(body, at):
    limits = obj(obj(body).get("rate_limits"))
    def parse(key):
        row = obj(limits.get(key))
        return window(row.get("used_percentage"), row.get("resets_at"), at)
    return snapshot("Claude Code", at, parse("five_hour"), parse("seven_day"),
                    authenticated=True if limits else None)


def sample_path():
    base = Path(os.getenv("XDG_CACHE_HOME", ""))
    if not base.is_absolute():
        base = Path.home()/".cache"
    return base/"nvlabs-ai-island"/"claude.json"


def save_sample(path, body, at):
    q = claude(body, at)
    if not q.available:
        return
    limits = {}
    for name, value, end in (("five_hour", q.session, q.session_reset),
                             ("seven_day", q.weekly, q.weekly_reset)):
        if value is not None:
            limits[name] = dict(used_percentage=value, resets_at=end.timestamp() if end else None)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        json.dump(dict(rate_limits=limits, observed=at.timestamp()), f)
    os.replace(f.name, path)


def read_sample(path, at, interval):
    try:
        data = obj(json.loads(path.read_text()))
        seen = stamp(data.get("observed"))
        if seen and 0 <= (age := (at-seen).total_seconds()) < 3600:
            q = claude(data, at)
            if q.available:
                return replace(q, last_success=seen, stale=age > interval)
    except (OSError, ValueError, RecursionError):
        pass
    return missing("Claude Code")


def retry_delay(value, at):
    try:
        if isinstance(value, str) and not value.isdigit():
            return max(0, ceil((parsedate_to_datetime(value)-at).total_seconds()))
        return max(0, ceil(float(value)))
    except (OverflowError, ValueError, TypeError):
        return 0


def failure(name, error, at):
    data = obj(error.get("data"))
    headers = obj(data.get("headers", error.get("headers")))
    message = " ".join(str(v) for v in (error.get("code"), data.get("status"),
                       data.get("statusCode"), error.get("message"))).lower()
    match = re.search(r"retry-after[:= ]+([0-9]+)", message)
    retry = max(retry_delay(value, at) for value in (
        data.get("retryAfter"), data.get("retryAfterSeconds"), error.get("retryAfter"),
        headers.get("retry-after"), headers.get("Retry-After"), match and match[1]))
    if re.search(r"\b429\b|too many requests|rate.limit", message):
        return missing(name, "Rate limited", retry=retry)
    if re.search(r"\b401\b|unauthorized|not logged in|login required|authentication required|not authenticated|expired (?:access )?token|token expired|refresh token|sign in again", message):
        return missing(name, "Sign in", False, retry)
    if re.search(r"\b50[0234]\b|connection|timed? ?out|network|dns|sending request", message):
        return missing(name, "Offline", retry=retry)
    return missing(name, retry=retry)


def cli_env():
    # Use the CLI's own local login. Do not inherit API keys or tracing configuration.
    return {k: os.environ[k] for k in ("HOME", "PATH", "USER", "LANG", "XDG_CONFIG_HOME",
            "XDG_STATE_HOME", "XDG_CACHE_HOME", "CODEX_HOME", "CLAUDE_CONFIG_DIR",
            "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS") if k in os.environ}


class CLI:
    """Own and cancel only the subprocess launched by this adapter."""
    child = None
    stopped = False

    def cancel(self):
        self.stopped = True
        proc = self.child
        if proc:
            proc.kill()

    def start(self, args, **kwargs):
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **kwargs)
        self.child = proc
        if self.stopped:
            proc.kill()
        return proc


class Claude(CLI):
    name = "Claude Code"

    def __init__(self, interval):
        self.interval = interval

    def refresh(self, at):
        env = dict(cli_env(), CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
        try:
            with self.start(["claude", "auth", "status", "--json"], cwd="/", env=env,
                            stdin=subprocess.DEVNULL) as proc:
                try:
                    auth = obj(json.loads(proc.communicate(timeout=6)[0]))
                finally:
                    if proc.poll() is None:
                        proc.kill()
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return missing(self.name)
        if auth.get("loggedIn") is False:
            return missing(self.name, "Sign in", False)
        if auth.get("loggedIn") is not True or auth.get("authMethod") != "claude.ai":
            return missing(self.name)
        return replace(read_sample(sample_path(), now(), self.interval), authenticated=True)


def rpc(proc):
    deadline = time.monotonic()+15
    pending = bytearray()

    def send(**message):
        proc.stdin.write(json.dumps(message).encode()+b"\n")
        proc.stdin.flush()

    def receive(request_id):
        while time.monotonic() < deadline:
            if b"\n" not in pending:
                if not select.select([proc.stdout], [], [], max(0, deadline-time.monotonic()))[0]:
                    break
                chunk = os.read(proc.stdout.fileno(), 65536)
                if not chunk or len(pending) > 2**20:
                    raise ValueError
                pending.extend(chunk)
                continue
            line, _, rest = pending.partition(b"\n")
            pending[:] = rest
            msg = obj(json.loads(line))
            if msg.get("id") == request_id and "method" not in msg:
                return msg
        raise TimeoutError

    send(id=1, method="initialize", params={"clientInfo":{"name":"kali_quota_island","version":"2.0"}})
    init = receive(1)
    if "error" in init:
        return init
    send(method="initialized")
    send(id=2, method="account/rateLimits/read", params={"excludeResetCreditDetails":True})
    return receive(2)


class Codex(CLI):
    name = "Codex"

    def refresh(self, at):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                args = ["codex", "app-server", "--listen", "stdio://", "--log-dir", tmp,
                        "-c", "analytics.enabled=false", "-c", "feedback.enabled=false"]
                with self.start(args, cwd=tmp, env=cli_env(), stdin=subprocess.PIPE) as proc:
                    try:
                        msg = rpc(proc)
                    finally:
                        proc.terminate()
                        try:
                            proc.wait(timeout=1)
                        except subprocess.TimeoutExpired:
                            proc.kill()
            if "error" in msg:
                return failure(self.name, obj(msg["error"]), now())
            return codex(msg.get("result"), now())
        except TimeoutError:
            return missing(self.name, "Offline")
        except (OSError, ValueError):
            return missing(self.name)
