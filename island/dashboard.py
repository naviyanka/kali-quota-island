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
    if q.source == "Live" and q.error:
        return ("Stale · " if q.stale and q.available else "") + q.error, "#F6C16F" if q.available else MUTED
    if not q.available:
        return "Offline", "#FF8985"
    if q.stale:
        return "Stale", "#F6C16F"
    if q.source == "Demo" and (q.session is None or q.weekly is None):
        return "Unknown", MUTED
    used = max(q.session or 0, q.weekly or 0)
    if used == 100:
        return "Exhausted", "#FF8985"
    if q.allowed is False:
        return "Restricted", "#FF8985"
    if used >= 90:
        return ("Warning" if q.source == "Demo" else "Critical"), "#FF9557"
    if used >= 80:
        return "Warning", "#F6C16F"
    return "Live" if q.source == "Live" else "Available", accent


def availability(q):
    if not q or not q.available or q.stale or q.error or q.source != "Live":
        return "Unknown"
    if q.allowed is False:
        return "Restricted"
    if q.session == 100 or q.weekly == 100:
        return "Exhausted"
    return "Available" if q.allowed is True else "Unknown"


def percent(n):
    return "N/A" if n is None else f"{n:g}%"


class Dashboard(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        assets = Path(__file__).with_name("assets")
        self.icons = [QSvgRenderer(str(assets / f"{name}.svg")) for name in ("claude", "codex")]
        self.motion = Motion(self, self.set_progress)
        self.progress = 0.
        self.settings = False
        self.mode = parent.mode
        self.sessions = []
        self.page = 0

    def set_progress(self, value):
        self.progress = value
        self.update()

    def animate(self):
        self.motion.move(0., 1., self.parent().cfg.animation_ms * 2)

    def details(self):
        lines = ["Live · subscription usage"]
        for q in self.quotas:
            auth = {True: "signed in", False: "signed out", None: "auth unknown"}[q.authenticated]
            when = q.last_success.astimezone().strftime("%H:%M:%S") if q.last_success else "N/A"
            lines.append(f"{q.name} · {status(q, WHITE)[0]} · {auth} · {when}")
            for i, (mins, value, end) in enumerate(q.extra, 1):
                duration = f"{mins} min" if mins else "N/A"
                reset = countdown(end, self.now) if end else "N/A"
                lines.append(f"  Extra {i} ({duration}) · {percent(value)} · reset {reset}")
        for session in self.sessions:
            count = len(session.agents) if session.workspaces is not None else "Unknown"
            spaces = session.workspaces if session.workspaces is not None else "Unknown"
            lines.append(f"{session.name} · {session.state} · {count} agents · {spaces} workspaces")
            lines.append(f"Active workspace {session.active} · Last activity Unknown")
        return "\n".join(lines)

    def pill(self, p, width, height):
        mid = width / 2
        y = height / 2
        for edge in (-21, 21):
            box(p, mid + edge - .5, y - 6, 1, 12, .5, "#383940")
        label(p, mid-20, y, 40, self.mode, 9, MUTED, True, Qt.AlignmentFlag.AlignCenter)
        for i, q in enumerate(self.quotas):
            x = mid + (-88 if not i else 26)
            self.icons[i].render(p, QRectF(x, y-9, 18, 18))
            label(p, x+21, y, 43, percent(q.session), 10 if len(percent(q.session)) > 4 else 12, status(q, ACCENTS[i])[1], True)

    def card(self, p, i):
        q = self.quotas[i]
        state, color = status(q, ACCENTS[i])
        compact = self.mode == "Live"
        box(p, 14, 0, 332, 110 if compact else 128, 16, "#16181E")
        self.icons[i].render(p, QRectF(28, 11, 21, 21))
        label(p, 56, 21, 154, q.name, 14, WHITE, True)
        label(p, 168, 21, 162, state, 11, color, True, RIGHT)
        for y, name, value in ((48, "5-hour usage", q.session), (82, "Weekly", q.weekly)):
            if compact:
                y = 42 if y == 48 else 70
            label(p, 30, y, 180, name, 12, "#CCD0DB")
            label(p, 245, y, 85, percent(value), 12, WHITE, True, RIGHT)
            box(p, 30, y+12, 300, 5, 2.5, "#30333C")
            if value:
                box(p, 30, y+12, 3*value*self.progress, 5, 2.5, color)
        reset = countdown(q.session_reset, self.now) if q.session_reset else "N/A"
        label(p, 30, 98 if compact else 113, 158, "Session reset  " + reset, 10, MUTED)
        if self.mode == "Live":
            weekly = countdown(q.weekly_reset, self.now) if q.weekly_reset else "N/A"
            label(p, 184, 98, 146, "Weekly reset  " + weekly, 10, MUTED, align=RIGHT)

    def pages(self):
        return [(s, s.agents[start:start+3]) for s in self.sessions
                for start in range(0, max(1, len(s.agents)), 3)]

    def activity(self, p):
        pages = self.pages()
        box(p, 14, 278, 332, 94, 14, "#16181E")
        label(p, 27, 293, 49, "Herdr", 12, WHITE, True)
        if not pages:
            label(p, 86, 293, 220, "Unavailable", 11, MUTED)
            label(p, 27, 332, 290, "Agent activity unknown", 11, MUTED)
            return
        session, agents = pages[self.page % len(pages)]
        count = len(session.agents) if session.workspaces is not None else "?"
        label(p, 78, 293, 96, session.name, 11, MUTED)
        label(p, 176, 293, 102, f"{session.state} · {count}", 11,
              GREEN if session.state == "Running" else MUTED)
        if len(pages) > 1:
            label(p, 264, 293, 68, f"{self.page%len(pages)+1}/{len(pages)}  ›", 11, WHITE, True, RIGHT)
        if not agents:
            summary = "No active agents" if session.state == "Stopped" or session.workspaces is not None else "Agent activity unknown"
            label(p, 27, 332, 290, summary, 11, MUTED)
        for i, agent in enumerate(agents):
            y = 316 + i*21
            index = {"Claude":0, "Codex":1}.get(agent.name)
            quota = availability(self.quotas[index] if index is not None else None)
            label(p, 27, y, 56, agent.name, 11, WHITE, True)
            label(p, 84, y, 62, agent.pane, 10, MUTED)
            color = {"Working":GREEN, "Input needed":"#F6C16F"}.get(agent.state, MUTED)
            label(p, 149, y, 100, agent.state, 11, color)
            label(p, 246, y, 86, quota, 10, GREEN if quota == "Available" else MUTED, align=RIGHT)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw(p, self.width(), self.height())

    def draw(self, p, width, height):
        p.scale(width/360, height/420)
        label(p, 20, 26, 190, "NVLabs AI Island", 17, WHITE, True)
        demo = self.mode == "Demo"
        badge = "#F6C16F" if demo else GREEN
        box(p, 207, 15, 63, 22, 11, "#31291D" if demo else "#17362C")
        box(p, 216, 23, 6, 6, 3, badge)
        label(p, 227, 26, 42, self.mode, 11, badge, True)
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
            p.translate(0, 52 + 138*i if demo else 46 + 115*i)
            self.card(p, i)
            p.restore()
        if demo:
            box(p, 14, 328, 332, 44, 14, "#16181E")
            label(p, 30, 350, 68, "Herdr", 14, WHITE, True)
            label(p, 94, 350, 114, "default", 12, MUTED)
            box(p, 268, 347, 6, 6, 3, GREEN)
            label(p, 280, 350, 55, "Running", 11, GREEN)
        else:
            self.activity(p)
        label(p, 21, 395, 200, "Updated  " + (self.updated.strftime("%H:%M:%S") if self.updated else "N/A"), 11, MUTED)
        box(p, 244, 381, 102, 28, 14, "#242730")
        action = "↻  Refresh" if demo else self.parent().reader.button()
        label(p, 244, 395, 102, action, 12, WHITE, True, Qt.AlignmentFlag.AlignCenter)
