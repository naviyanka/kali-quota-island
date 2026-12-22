import fcntl
import json
import re
import tempfile
import logging
import os
from dataclasses import asdict, dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path


@dataclass(frozen=True)
class Config:
    position: str = "below"
    x_offset: int = 0
    y_offset: int = 3
    width: int = 200
    height: int = 28
    expanded_width: int = 360
    expanded_height: int = 420
    theme: str = "midnight"
    animation_ms: int = 220
    hover: bool = False
    refresh_seconds: int = 300
    herdr_seconds: int = 60

    show_claude: bool = True
    show_codex: bool = True
    show_herdr: bool = True
    remaining: bool = False
    claude_color: str = "#DC9776"
    codex_color: str = "#74D9AD"
    notify_quota: bool = True
    notify_reset: bool = True
    notify_input: bool = True
    notify_done: bool = False
    thresholds: tuple = (80, 90, 100)
    cooldown: int = 300

    def __post_init__(self):
        limits = dict(cooldown=(0,86400), x_offset=(-10000, 10000), y_offset=(-10000, 10000),
                      width=(196, 320), height=(26, 48), expanded_width=(330, 720),
                      expanded_height=(390, 840), animation_ms=(0, 2000),
                      refresh_seconds=(1, 86400), herdr_seconds=(5, 3600))
        for key, (low, high) in limits.items():
            value = getattr(self, key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(key)
        if self.position not in ("below", "overlay") or self.theme not in ("midnight", "slate"):
            raise ValueError("position or theme")
        for name in ("hover", "show_claude", "show_codex", "show_herdr", "remaining",
                     "notify_quota", "notify_reset", "notify_input", "notify_done"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(name)
        if not (self.show_claude or self.show_codex):
            raise ValueError("Choose at least one provider")
        for color in (self.claude_color, self.codex_color):
            if not isinstance(color, str) or not re.fullmatch("#[0-9a-fA-F]{6}", color):
                raise ValueError("Use #RRGGBB colours")
        levels = self.thresholds
        if (not isinstance(levels, (tuple, list)) or len(levels) != 3 or
            any(type(n) is not int for n in levels) or not 0 < levels[0] < levels[1] < levels[2] <= 100):
            raise ValueError("Use three increasing thresholds")
        object.__setattr__(self, "thresholds", tuple(levels))


def folder(key):
    base = Path(os.getenv(f"XDG_{key}_HOME", ""))
    default = {"CONFIG":".config", "STATE":".local/state", "CACHE":".cache"}[key]
    path = (base if base.is_absolute() else Path.home()/default)/"nvlabs-ai-island"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def instance(path):
    lock = open(path, "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        return None
    return lock


def write_json(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        try:
            json.dump(data, f, indent=2)
            f.write("\n")
            f.flush()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def save(cfg):
    write_json(folder("CONFIG")/"config.json", asdict(cfg))


def load(path):
    try:
        if not path.exists():
            write_json(path, asdict(Config()))
        return Config(**json.loads(path.read_text()))
    except (ValueError, TypeError, OSError):
        logging.warning("Invalid or unreadable configuration, using defaults")
        return Config()


def setup():
    folder("CACHE")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(folder("STATE") / "island.log",
                                                     maxBytes=131072, backupCount=2)])
    return load(folder("CONFIG") / "config.json")
