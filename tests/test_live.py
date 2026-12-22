import os
import subprocess
import sys
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from island import providers
from island.config import Config
from island.dashboard import status

NOW = datetime(2026, 12, 23, tzinfo=timezone.utc)
END = int(NOW.timestamp()) + 600
CLAUDE = {"rate_limits": {"five_hour": {"used_percentage": 31.5, "resets_at": END},
                          "seven_day": {"used_percentage": 90, "resets_at": END + 100}}}
CODEX = {"primary": {"usedPercent": 0, "windowDurationMins": 300, "resetsAt": END},
         "secondary": {"usedPercent": 100, "windowDurationMins": 10080, "resetsAt": END + 3600}}


class LiveTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(Config().refresh_seconds, 300)

    def test_codex_windows(self):
        from island.live import codex
        data = codex({"rateLimitsByLimitId": {"codex": CODEX, "other": CODEX},
                      "ordinaryUsageAllowed": False}, NOW)
        self.assertEqual((data.session, data.weekly), (0, 100))
        self.assertEqual(data.weekly_reset.timestamp(), END + 3600)
        self.assertFalse(data.allowed)
        self.assertEqual(len(data.extra), 2)
        self.assertTrue(data.authenticated)
        weekly = codex({"rateLimits": {"primary": CODEX["secondary"]}}, NOW)
        self.assertEqual((weekly.session, weekly.weekly), (None, 100))
        self.assertIsNone(weekly.session_reset)

    def test_bad_inputs(self):
        from island.live import codex, claude
        for value in (-1, 101, True, "2", float("nan"), {}, None):
            q = codex({"rateLimits": {"primary": dict(CODEX["primary"], usedPercent=value)}}, NOW)
            self.assertIsNone(q.session)
            self.assertFalse(q.available)
        for body in ({}, [], None, {"rate_limits": 1}, {"rate_limits": {"five_hour": []}}):
            self.assertIsNone(claude(body, NOW).session)
        q = claude({"rate_limits": {"five_hour": {"used_percentage": 5, "resets_at": 10**40}}}, NOW)
        self.assertIsNone(q.session_reset)
        self.assertIsNone(claude(CLAUDE, NOW+timedelta(hours=1)).weekly)

    def test_private_cache(self):
        from island.live import save_sample, read_sample
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"usage"
            body = dict(CLAUDE, session_id="SECRET", transcript_path="SECRET")
            save_sample(path, body, NOW)
            self.assertNotIn("SECRET", path.read_text())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            q = read_sample(path, NOW, 300)
            self.assertEqual((q.session, q.weekly), (31.5, 90))
            self.assertEqual(q.session_reset.timestamp(), END)
            self.assertTrue(read_sample(path, NOW+timedelta(seconds=301), 300).stale)
            self.assertFalse(read_sample(path, NOW+timedelta(hours=1), 300).available)
            path.write_text("{")
            self.assertFalse(read_sample(path, NOW, 300).available)

    def test_error_redaction(self):
        from island.live import failure
        for code, state in [(401, "Sign in"), (429, "Rate limited"), (503, "Offline")]:
            q = failure("Codex", {"code": code, "message": "SECRET", "data": {"retryAfter": 701}}, NOW)
            self.assertEqual(q.error, state)
            self.assertNotIn("SECRET", repr(q))
            if code == 401:
                self.assertFalse(q.authenticated)
            if code == 429:
                self.assertEqual(q.retry_after, 701)
        self.assertEqual(failure("Codex", {"message":"HTTP 429 Retry-After: 600"}, NOW).retry_after, 600)

    def test_colors(self):
        values = [providers.Quota("Test", True, n, 0, None, None, NOW, "Live") for n in (79,80,90,100)]
        self.assertEqual(len({status(q,"green")[1] for q in values}), 4)

    def test_cli_bridge(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, XDG_CACHE_HOME=folder)
            data = {"rate_limits":{"five_hour":{"used_percentage":0,"resets_at":4102444800}},
                    "transcript_path":"SECRET"}
            proc = subprocess.run([sys.executable, "-I", "island/claude_status.py"],
                                  env=env, input=json.dumps(data), text=True, capture_output=True)
            self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "", ""))
            body = (Path(folder)/"nvlabs-ai-island"/"claude.json").read_text()
            self.assertNotIn("SECRET", body)
            self.assertEqual(json.loads(body)["rate_limits"], data["rate_limits"])

    def test_auth_failure_and_env(self):
        from island.live import Claude
        with patch.dict(os.environ, {"OPENAI_API_KEY":"SECRET"}), patch("island.live.subprocess.Popen") as run:
            run.return_value.__enter__.return_value.communicate.return_value = (
                b'{"loggedIn":false,"email":"SECRET"}', None)
            q = Claude(300).refresh(NOW)
            self.assertFalse(q.authenticated)
            self.assertNotIn("SECRET", repr(q))
            self.assertNotIn("OPENAI_API_KEY", run.call_args.kwargs["env"])

    def test_retry_headers(self):
        from island.live import failure
        q = failure("Codex", {"message":"HTTP 429", "data":{
            "headers":{"Retry-After":"Wed, 23 Dec 2026 01:00:00 GMT"}}}, NOW)
        self.assertEqual(q.retry_after, 3600)
        q = failure("Codex", {"code":-32000, "data":{"statusCode":429, "retryAfterSeconds":800}}, NOW)
        self.assertEqual((q.error, q.retry_after), ("Rate limited", 800))
