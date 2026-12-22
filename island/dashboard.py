from pathlib import Path

from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QWidget

from .motion import Motion
from .providers import countdown

WHITE, MUTED, GREEN = "#F4F5F8", "#A4A8B4", "#74D9AD"
ACCENTS = ("#DC9776", GREEN)
LEFT, RIGHT = Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight


def label(p, x, y, w, text, size=12, color=WHITE, bold=False, align=LEFT):
    font = QFont("DejaVu Sans")
    font.setPixelSize(size)
    font.setBold(bold)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(QRectF(x, y - 12, w, 24), align | Qt.AlignmentFlag.AlignVCenter, text)


def box(p, x, y, w, h, r, color):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def status(q, accent):
    if not q.available:
        return "Offline", "#FF8985"
    if q.stale:
        return "Stale", "#F6C16F"
    if q.session is None or q.weekly is None:
        return "Unknown", MUTED
    used = max(q.session, q.weekly)
    if used == 100:
        return "Exhausted", "#FF8985"
    if used >= 90:
        return "Critical", "#FF9557"
    if used >= 80:
        return "Warning", "#F6C16F"
    return "Available", accent


def percent(n):
    return "—" if n is None else f"{n}%"


class Dashboard(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        assets = Path(__file__).with_name("assets")
        self.icons = [QSvgRenderer(str(assets / f"{name}.svg")) for name in ("claude", "codex")]
        self.motion = Motion(self, self.set_progress)
        self.progress = 0.
        self.settings = False

    def set_progress(self, value):
        self.progress = value
        self.update()

    def animate(self):
        self.motion.move(0., 1., self.parent().cfg.animation_ms * 2)

    def pill(self, p, width, height):
        mid = width / 2
        y = height / 2
        for edge in (-21, 21):
            box(p, mid + edge - .5, y - 6, 1, 12, .5, "#383940")
        label(p, mid-20, y, 40, "Demo", 9, MUTED, True, Qt.AlignmentFlag.AlignCenter)
        for i, q in enumerate(self.quotas):
            x = mid + (-88 if not i else 26)
            self.icons[i].render(p, QRectF(x, y-9, 18, 18))
            label(p, x+21, y, 43, percent(q.session), 12, status(q, ACCENTS[i])[1], True)

    def card(self, p, i):
        q = self.quotas[i]
        state, color = status(q, ACCENTS[i])
        box(p, 14, 0, 332, 128, 16, "#16181E")
        self.icons[i].render(p, QRectF(28, 11, 21, 21))
        label(p, 56, 21, 154, q.name, 14, WHITE, True)
        label(p, 210, 21, 120, state, 11, color, True, RIGHT)
        for y, name, value in ((48, "5-hour usage", q.session), (82, "Weekly", q.weekly)):
            label(p, 30, y, 180, name, 12, "#CCD0DB")
            label(p, 245, y, 85, percent(value), 12, WHITE, True, RIGHT)
            box(p, 30, y+12, 300, 5, 2.5, "#30333C")
            if value:
                box(p, 30, y+12, 3*value*self.progress, 5, 2.5, color)
        label(p, 30, 113, 300, "Session reset   " + countdown(q.session_reset, self.now), 11, MUTED)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw(p, self.width(), self.height())

    def draw(self, p, width, height):
        p.scale(width/360, height/420)
        label(p, 20, 26, 190, "NVLabs AI Island", 17, WHITE, True)
        box(p, 207, 15, 63, 22, 11, "#31291D")
        box(p, 216, 23, 6, 6, 3, "#F6C16F")
        label(p, 227, 26, 42, "Demo", 11, "#F6C16F", True)
        label(p, 306, 26, 32, "⚙", 21, MUTED, align=Qt.AlignmentFlag.AlignCenter)
        if self.settings:
            label(p, 22, 80, 300, "Settings", 16, WHITE, True)
            cfg = self.parent().cfg
            for i, (name, value) in enumerate((("Position", cfg.position), ("Theme", cfg.theme),
                                              ("Hover expansion", "On" if cfg.hover else "Off"),
                                              ("Refresh interval", f"{cfg.refresh_seconds}s"),
                                              ("Animation", f"{cfg.animation_ms} ms"))):
                label(p, 22, 124+i*36, 200, name, 13, MUTED)
                label(p, 224, 124+i*36, 112, value, 13, WHITE, True, RIGHT)
            label(p, 22, 320, 320, "Edit config.json in the XDG config folder.", 12)
            label(p, 22, 344, 320, "Restart to apply. Click ⚙ to return.", 12, MUTED)
            return
        for i in range(2):
            p.save()
            p.translate(0, 52 + 138*i)
            self.card(p, i)
            p.restore()
        box(p, 14, 328, 332, 44, 14, "#16181E")
        label(p, 30, 350, 68, "Herdr", 14, WHITE, True)
        label(p, 94, 350, 114, "default", 12, MUTED)
        box(p, 268, 347, 6, 6, 3, GREEN)
        label(p, 280, 350, 55, "Running", 11, GREEN)
        label(p, 21, 395, 200, "Updated  " + self.updated.strftime("%H:%M:%S"), 11, MUTED)
        box(p, 244, 381, 102, 28, 14, "#242730")
        label(p, 244, 395, 102, "↻  Refresh", 12, WHITE, True, Qt.AlignmentFlag.AlignCenter)
