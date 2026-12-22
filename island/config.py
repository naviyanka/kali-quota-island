import json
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

    def __post_init__(self):
        limits = dict(x_offset=(-10000, 10000), y_offset=(-10000, 10000),
                      width=(196, 320), height=(26, 48), expanded_width=(330, 720),
                      expanded_height=(390, 840), animation_ms=(0, 2000),
                      refresh_seconds=(1, 86400), herdr_seconds=(5, 3600))
        for key, (low, high) in limits.items():
            value = getattr(self, key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(key)
        if self.position not in ("below", "overlay") or self.theme not in ("midnight", "slate"):
            raise ValueError("position or theme")
        if type(self.hover) is not bool:
            raise ValueError("hover")


def load(path):
    try:
        if not path.exists():
            path.write_text(json.dumps(asdict(Config()), indent=2) + "\n")
        return Config(**json.loads(path.read_text()))
    except (ValueError, TypeError, OSError):
        logging.warning("Invalid or unreadable configuration, using defaults")
        return Config()


def setup():
    dirs = {}
    for key, default in (("CONFIG", ".config"), ("CACHE", ".cache"), ("STATE", ".local/state")):
        base = Path(os.getenv(f"XDG_{key}_HOME", ""))
        folder = (base if base.is_absolute() else Path.home() / default) / "nvlabs-ai-island"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        dirs[key] = folder
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(dirs["STATE"] / "island.log",
                                                     maxBytes=131072, backupCount=2)])
    return load(dirs["CONFIG"] / "config.json")
