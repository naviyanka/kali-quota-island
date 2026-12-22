from datetime import datetime, timezone

from PyQt6.QtCore import QEvent, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QPainter, QPainterPath, QRegion
from PyQt6.QtWidgets import QApplication, QWidget

from .dashboard import Dashboard, box
from .motion import Motion
from .monitor import Monitor, current
from .herdr import Herdr
from .x11 import Desktop


def geometry(cfg, screen, available, fraction):
    area = available if cfg.position == "below" else screen
    w = min(area.width(), round(cfg.width + fraction*(cfg.expanded_width-cfg.width)))
    h = min(area.height(), round(cfg.height + fraction*(cfg.expanded_height-cfg.height)))
    x = screen.x() + (screen.width()-w)//2 + cfg.x_offset
    return QRect(max(area.x(), min(x, area.right()+1-w)),
                 area.y()+max(0, min(cfg.y_offset, area.height()-h)), w, h)


class Island(QWidget):
    def __init__(self, cfg, providers, live=False):
        flags = Qt.WindowType
        super().__init__(None, flags.Tool | flags.FramelessWindowHint | flags.WindowStaysOnTopHint |
                         flags.NoDropShadowWindowHint)
        self.cfg, self.providers = cfg, providers
        self.mode = "Live" if live else "Demo"
        self.setWindowTitle("NVLabs AI Island · " + self.mode)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Demo · Simulated usage")
        app = QApplication.instance()
        self.desktop = Desktop(self) if app.platformName() == "xcb" else None
        self.alpha = not self.desktop or self.desktop.composite
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, self.alpha)
        self.panel = Dashboard(self)
        self.expanded = False
        self.fraction = 0.
        self.motion = Motion(self, self.layout_frame)
        self.reader = Monitor(self, providers, cfg.refresh_seconds) if live else None
        self.herdr = Herdr(self, cfg.herdr_seconds) if live else None
        self.timer = QTimer(self)
        if live:
            self.tick()
            self.herdr.changed.connect(self.activity_changed)
            app.aboutToQuit.connect(self.herdr.stop)
            self.herdr.scan()
            self.timer.timeout.connect(self.tick)
            self.timer.start(15000)
        else:
            self.refresh()
            self.timer.timeout.connect(self.refresh)
            self.timer.start(cfg.refresh_seconds * 1000)
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.hovered = False
        self.monitor = None
        app.primaryScreenChanged.connect(self.bind_screen)
        self.bind_screen(app.primaryScreen())
        if self.desktop:
            app.aboutToQuit.connect(self.desktop.close)

    def start(self):
        if self.desktop:
            self.desktop.check()
        else:
            self.show()

    def bind_screen(self, screen):
        if not screen:
            return
        if self.monitor and self.monitor in QApplication.screens():
            self.monitor.geometryChanged.disconnect(self.reposition)
            self.monitor.availableGeometryChanged.disconnect(self.reposition)
        self.monitor = screen
        screen.geometryChanged.connect(self.reposition)
        screen.availableGeometryChanged.connect(self.reposition)
        self.reposition()

    def reposition(self):
        self.layout_frame(self.fraction)

    def layout_frame(self, fraction):
        self.fraction = fraction
        screen = self.monitor
        self.setGeometry(geometry(self.cfg, screen.geometry(), screen.availableGeometry(), fraction))
        self.radius = self.cfg.height/2*(1-fraction) + 24*fraction
        if not self.alpha:
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)
            self.setMask(QRegion(path.toFillPolygon().toPolygon()))
        if fraction == 1:
            self.panel.setGeometry(self.rect())
        self.panel.setVisible(fraction == 1)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = "#08090B" if self.cfg.theme == "midnight" else "#242935"
        box(p, 0, 0, self.width(), self.height(), self.radius, color)
        if self.fraction < 1:
            p.setOpacity(1-self.fraction)
            self.panel.pill(p, self.width(), self.height())
            if self.fraction > .4:
                p.setOpacity((self.fraction-.4)/.6)
                clip = QPainterPath()
                clip.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)
                p.setClipPath(clip)
                p.translate((self.width()-self.cfg.expanded_width)/2,
                            (self.height()-self.cfg.expanded_height)/2)
                self.panel.draw(p, self.cfg.expanded_width, self.cfg.expanded_height)

    def tick(self):
        self.panel.now = datetime.now(timezone.utc)
        if self.reader:
            self.panel.quotas = [current(q, self.panel.now, self.reader.interval)
                                 for q in self.reader.results]
            self.panel.updated = max((q.last_success.astimezone() for q in self.panel.quotas
                                      if q.last_success), default=None)
            self.setToolTip(self.panel.details())
            self.update()
        self.panel.update()

    def activity_changed(self, sessions):
        self.panel.sessions = sessions
        self.panel.page %= max(1, len(self.panel.pages()))
        self.setToolTip(self.panel.details())
        self.panel.update()

    def refresh(self):
        if self.reader:
            self.reader.poll(manual=True)
            self.panel.update()
            return
        self.tick()
        self.panel.updated = self.panel.now.astimezone()
        self.panel.quotas = [provider.refresh(self.panel.now) for provider in self.providers]
        self.update()

    def expand(self, value, hover=False):
        if self.expanded == value:
            return
        self.expanded = value
        self.hovered = hover
        self.panel.settings = False
        if value:
            self.tick()
            if not self.reader:
                self.clock.start(15000)
            self.panel.animate()
            if not hover:
                self.activateWindow()
        else:
            self.clock.stop()
        self.motion.move(self.fraction, float(value), self.cfg.animation_ms)

    def collapse_immediately(self):
        self.expand(False)
        self.motion.stop()
        self.panel.motion.stop()
        self.layout_frame(0.)

    def enterEvent(self, event):
        if self.cfg.hover and not self.expanded:
            self.expand(True, True)

    def leaveEvent(self, event):
        if self.hovered:
            self.expand(False)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            if getattr(self, "expanded", False):
                self.expand(False)
        super().changeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.expand(False)
        else:
            super().keyPressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            QApplication.quit()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()*360/self.width()
        y = event.position().y()*420/self.height()
        if self.expanded and x >= 300 and y <= 50:
            self.panel.settings = not self.panel.settings
            self.panel.update()
        elif (self.herdr and self.fraction == 1 and not self.panel.settings
              and 14 <= x <= 346 and 278 <= y < 372):
            pages = self.panel.pages()
            if pages:
                session, agents = pages[self.panel.page]
                if y < 306:
                    self.panel.page = (self.panel.page+1) % len(pages)
                    self.panel.update()
                else:
                    index = int((y-306)//21)
                    if index < len(agents):
                        self.herdr.focus(session, agents[index])
        elif self.expanded and not self.panel.settings and x >= 240 and y >= 375:
            self.refresh()
            self.panel.animate()
        else:
            self.expand(not self.expanded)
