from pathlib import Path

from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter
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
    text = QFontMetrics(font).elidedText(text, Qt.TextElideMode.ElideRight, int(w))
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
        self.art = [(assets / f"{name}.svg").read_bytes() for name in ("claude","codex")]
        self.recolor()
        self.motion = Motion(self, self.set_progress)
        self.progress = 0.
        self.settings = False
        self.mode = parent.mode
        self.sessions = []
        self.page = 0

    def recolor(self):
        cfg = self.parent().cfg
        self.accents = (cfg.claude_color, cfg.codex_color)
        self.icons = [QSvgRenderer(svg.replace(old.encode(), new.encode()))
                      for svg,old,new in zip(self.art,ACCENTS,self.accents)]

    def visible_indices(self):
        cfg = self.parent().cfg
        return [i for i,show in enumerate((cfg.show_claude,cfg.show_codex)) if show]

    def value(self,n):
        return 100-n if self.parent().cfg.remaining and n is not None else n

    def set_progress(self, value):
        self.progress = value
        self.update()

    def animate(self):
        self.motion.move(0., 1., self.parent().cfg.animation_ms * 2)

    def details(self):
        lines = ["Live · subscription usage"]
        for i in self.visible_indices():
            q = self.quotas[i]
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
        shown = self.visible_indices()
        both = len(shown)==2
        for edge in ((-22,22) if both else (13,)):
            box(p, mid+edge, y-6, 1, 12, .5, "#363940")
        caption = self.mode + (" ↓" if self.parent().cfg.remaining else "")
        label(p, mid-21 if both else mid+18, y, 42, caption, 9, MUTED, True, Qt.AlignmentFlag.AlignCenter)
        for i in shown:
            q = self.quotas[i]
            x = mid + ((-89,28)[i] if both else -55)
            self.icons[i].render(p, QRectF(x,y-9,18,18))
            text = percent(self.value(q.session))
            color = status(q,self.accents[i])[1]
            label(p,x+21,y,45,text,10 if len(text)>4 else 12,color,True)
            if q.stale:
                box(p,x+14,y-9,5,5,2.5,"#F6C16F")

    def card(self, p, i):
        q = self.quotas[i]
        state, color = status(q, self.accents[i])
        box(p, 14, 0, 332, 109, 15, "#16181E")
        self.icons[i].render(p, QRectF(28,10,21,21))
        label(p, 56, 20, 125, q.name, 14, WHITE, True)
        label(p, 173, 20, 157, state, 11, color, True, RIGHT)
        for y,name,value,reset in ((46,"5-hour",q.session,q.session_reset),
                                   (80,"Weekly",q.weekly,q.weekly_reset)):
            label(p,30,y,87,name,12,"#D6D8E0")
            when = countdown(reset,self.now) if reset else "N/A"
            label(p,115,y,145,"Reset  " + when,10,MUTED)
            used = self.value(value)
            label(p,260,y,70,percent(used),12,WHITE,True,RIGHT)
            box(p,30,y+11,300,5,2.5,"#30333C")
            if used:
                box(p,30,y+11,3*used*self.progress,5,2.5,color)

    def pages(self):
        return [(s, s.agents[start:start+3]) for s in self.sessions
                for start in range(0, max(1, len(s.agents)), 3)]

    def activity(self, p):
        pages = self.pages()
        box(p, 14, 278, 332, 94, 15, "#16181E")
        label(p, 27, 293, 49, "Herdr", 12, WHITE, True)
        if not pages:
            label(p, 86, 293, 220, "Unavailable", 11, MUTED)
            label(p, 27, 332, 290, "Agent activity unknown", 11, MUTED)
            return
        session, agents = pages[self.page % len(pages)]
        count = len(session.agents) if session.workspaces is not None else "?"
        label(p, 78, 293, 89, session.name, 11, MUTED)
        label(p, 171, 293, 92, f"{session.state} · {count}", 11,
              GREEN if session.state == "Running" else MUTED)
        if len(pages) > 1:
            label(p, 264, 293, 68, f"{self.page%len(pages)+1}/{len(pages)}  ›", 11, WHITE, True, RIGHT)
        if not agents:
            summary = "No active agents" if session.state == "Stopped" or session.workspaces is not None else "Agent activity unknown"
            label(p, 27, 332, 290, summary, 11, MUTED)
        for i, agent in enumerate(agents):
            y = 316 + i*21
            index = {"Claude":0, "Codex":1}.get(agent.name)
            quota = availability(self.quotas[index] if index in self.visible_indices() else None)
            if index is not None:
                box(p, 27, y-2, 4, 4, 2, self.accents[index])
            label(p, 36, y, 49, agent.name, 11, WHITE, True)
            label(p, 89, y, 56, agent.pane, 10, MUTED)
            color = {"Working":GREEN, "Input needed":"#F6C16F"}.get(agent.state, MUTED)
            label(p, 149, y, 100, agent.state, 11, color)
            label(p, 246, y, 86, quota, 10, GREEN if quota == "Available" else MUTED, align=RIGHT)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw(p, self.width(), self.height())

    def activity_top(self):
        return 46 + 116*len(self.visible_indices())

    def logical_height(self):
        if self.settings:
            return 420
        return self.activity_top() + (142 if self.parent().cfg.show_herdr else 42)

    def draw(self, p, width, height):
        p.scale(width/360, height/self.logical_height())
        label(p, 20, 24, 190, "Settings" if self.settings else "Kali Quota Island", 16, WHITE, True)
        demo = self.mode == "Demo"
        badge = "#F6C16F" if demo else GREEN
        box(p, 207, 15, 63, 22, 11, "#31291D" if demo else "#17362C")
        box(p, 216, 23, 6, 6, 3, badge)
        label(p, 227, 26, 42, self.mode, 11, badge, True)
        label(p, 306, 24, 32, "×" if self.settings else "⚙", 21, MUTED, align=Qt.AlignmentFlag.AlignCenter)
        if self.settings:
            return
        cfg = self.parent().cfg
        if cfg.remaining:
            label(p,274,25,36,"Left",10,MUTED)
        for row,i in enumerate(self.visible_indices()):
            p.save()
            p.translate(0, 46+116*row)
            self.card(p,i)
            p.restore()
        if cfg.show_herdr:
            p.save()
            p.translate(0, self.activity_top()-278)
            self.activity(p)
            p.restore()
        p.translate(0, self.logical_height()-420)
        label(p, 21, 395, 200, "Updated  " + (self.updated.strftime("%H:%M:%S") if self.updated else "N/A"), 11, MUTED)
        box(p, 244, 381, 102, 28, 14, "#242730")
        action = "↻  Refresh" if demo else self.parent().reader.button()
        label(p, 244, 395, 102, action, 12, WHITE, True, Qt.AlignmentFlag.AlignCenter)
