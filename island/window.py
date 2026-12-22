import time
from datetime import datetime, timezone

from PyQt6.QtCore import QEvent, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QPainter, QPainterPath, QRegion
from PyQt6.QtWidgets import QApplication, QWidget

from .dashboard import Dashboard, box
from .motion import Motion
from .monitor import Monitor, current
from .herdr import Herdr, Session, Agent
from .settings import Settings
from .x11 import Desktop


def geometry(cfg, screen, available, fraction, expanded_height=None):
    area = available if cfg.position == "below" else screen
    w = min(area.width(), round(cfg.width + fraction*(cfg.expanded_width-cfg.width)))
    h = min(area.height(), round(cfg.height + fraction*((expanded_height or cfg.expanded_height)-cfg.height)))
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
        self.setWindowTitle("Kali Quota Island · " + self.mode)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Demo · Simulated usage")
        app = QApplication.instance()
        self.desktop = Desktop(self) if app.platformName() == "xcb" else None
        if self.desktop and cfg.position == "overlay":
            self.setWindowFlag(flags.X11BypassWindowManagerHint)
        self.alpha = not self.desktop or self.desktop.composite
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, self.alpha)
        self.panel = Dashboard(self)
        self.editor = None
        self.alerts = None
        self.sleep_offset = time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()
        self.expanded = False
        self.fraction = 0.
        self.motion = Motion(self, self.layout_frame)
        self.reader = Monitor(self, providers, cfg.refresh_seconds) if live else None
        self.herdr = Herdr(self, cfg.herdr_seconds) if live else None
        self.timer = QTimer(self)
        if live:
            self.tick()
            self.herdr.changed.connect(self.activity_changed)
            app.aboutToQuit.connect(self.shutdown)
            if cfg.show_herdr:
                self.herdr.scan()
            else:
                self.herdr.stop()
            self.timer.timeout.connect(self.tick)
            self.timer.start(15000)
        else:
            self.panel.sessions = [Session("default","Running",active="w1",workspaces=1,agents=(
                Agent("Claude","w1:p1","w1","Working"), Agent("Codex","w1:p2","w1","Idle")))]
            self.refresh()
            self.timer.timeout.connect(self.refresh)
            self.timer.start(cfg.refresh_seconds * 1000)
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.pinned = False
        self.inside = False
        self.hover_timer = QTimer(self)
        self.hover_timer.setSingleShot(True)
        self.hover_timer.setInterval(150)
        self.hover_timer.timeout.connect(self.open_hover)
        self.leave_timer = QTimer(self)
        self.leave_timer.setSingleShot(True)
        self.leave_timer.setInterval(300)
        self.leave_timer.timeout.connect(self.close_hover)
        self.countdown = QTimer(self)
        self.countdown.setInterval(1000)
        self.countdown.timeout.connect(self.tick)
        self.countdown.start()
        self.monitor = None
        app.primaryScreenChanged.connect(self.bind_screen)
        self.bind_screen(app.primaryScreen())
        if self.desktop:
            app.aboutToQuit.connect(self.desktop.close)

    def shutdown(self):
        self.timer.stop()
        self.clock.stop()
        self.alerts = None
        if self.herdr:
            self.herdr.stop()
        if self.reader:
            self.reader.stop()

    def settings_open(self, show):
        self.panel.settings = show
        if show:
            self.hover_timer.stop()
            self.leave_timer.stop()
            if self.editor is None:
                self.editor = Settings(self)
            self.editor.populate(self.cfg)
        self.reposition()
        if self.editor:
            self.editor.setVisible(show)
        self.panel.update()

    def apply_config(self, cfg):
        previous = self.cfg
        self.cfg = cfg
        if self.desktop and previous.position != cfg.position:
            # Changing this native flag unmaps the widget. Restore its anchored geometry.
            self.setWindowFlag(Qt.WindowType.X11BypassWindowManagerHint, cfg.position == "overlay")
            self.reposition()
            self.start()
        self.panel.recolor()
        self.settings_open(False)
        if self.reader:
            self.reader.configure(cfg.refresh_seconds)
            if cfg.show_herdr:
                self.herdr.timer.start(cfg.herdr_seconds*1000)
                if not previous.show_herdr:
                    self.herdr.scan()
            else:
                self.herdr.stop()
            self.tick()
        else:
            self.timer.start(cfg.refresh_seconds*1000)
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if self.desktop and self.cfg.position == "overlay":
            self.raise_()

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
        self.target_height = round(self.cfg.expanded_height*self.panel.logical_height()/420)
        self.setGeometry(geometry(self.cfg, screen.geometry(), screen.availableGeometry(),
                                  fraction, self.target_height))
        self.radius = self.cfg.height/2*(1-fraction) + 24*fraction
        if not self.alpha:
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)
            self.setMask(QRegion(path.toFillPolygon().toPolygon()))
        if fraction == 1:
            self.panel.setGeometry(self.rect())
            if self.editor:
                top = round(49*self.height()/420)
                self.editor.setGeometry(0,top,self.width(),self.height()-top)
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
                            (self.height()-self.target_height)/2)
                self.panel.draw(p, self.cfg.expanded_width, self.target_height)

    def tick(self):
        self.panel.now = datetime.now(timezone.utc)
        if self.reader:
            offset = time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()
            slept = offset - self.sleep_offset
            self.sleep_offset = offset
            if slept > 1:
                self.reader.resume(slept)
                if self.cfg.show_herdr:
                    self.herdr.scan()
                self.reposition()
            self.panel.quotas = [current(q, self.panel.now, self.reader.interval)
                                 for q in self.reader.results]
            shown = [self.panel.quotas[i] for i in self.panel.visible_indices()]
            self.panel.updated = max((q.last_success.astimezone() for q in shown
                                      if q.last_success), default=None)
            if self.alerts:
                self.alerts.quotas(self.cfg, self.panel.quotas, self.panel.now)
            self.setToolTip(self.panel.details())
            self.update()
        self.panel.update()

    def activity_changed(self, sessions):
        if self.alerts and self.cfg.show_herdr:
            self.alerts.activity(self.cfg, sessions, datetime.now(timezone.utc))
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
        self.inside = value
        if not value:
            self.pinned = False
        if self.panel.settings:
            self.settings_open(False)
        if value:
            self.tick()
            if not self.reader:
                self.clock.start(15000)
            self.panel.animate()
            if not hover:
                self.take_focus()
        else:
            if self.desktop:
                self.desktop.restore_focus()
            self.clock.stop()
        self.motion.move(self.fraction, float(value), self.cfg.animation_ms)

    def take_focus(self):
        if self.isActiveWindow():
            return
        if self.desktop and self.cfg.position == "overlay":
            self.desktop.remember_focus()
        self.activateWindow()

    def open_hover(self):
        if self.inside and not self.pinned and not self.expanded:
            self.expand(True, True)

    def close_hover(self):
        if not self.inside and not self.pinned and not self.panel.settings:
            self.expand(False)

    def enterEvent(self, event):
        self.inside = True
        self.leave_timer.stop()
        if self.cfg.hover and not self.pinned and not self.expanded:
            self.hover_timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.inside = False
        self.hover_timer.stop()
        if self.cfg.hover and not self.pinned and self.expanded:
            self.leave_timer.start()
        super().leaveEvent(event)

    def collapse_immediately(self):
        self.expand(False)
        self.motion.stop()
        self.panel.motion.stop()
        self.layout_frame(0.)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            if getattr(self, "expanded", False) and not self.pinned:
                self.expand(False)
        super().changeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.pinned = False
            self.hover_timer.stop()
            self.leave_timer.stop()
            self.settings_open(False)
            self.collapse_immediately()
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event):
        pages = self.panel.pages()
        if self.expanded and not self.panel.settings and self.cfg.show_herdr and len(pages)>1:
            self.panel.page = (self.panel.page + (-1 if event.angleDelta().y()>0 else 1)) % len(pages)
            self.panel.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            QApplication.quit()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()*360/self.width()
        height = self.panel.logical_height()
        y = event.position().y()*height/self.height()
        row_y = y - self.panel.activity_top()
        if self.expanded and x >= 300 and y <= 50:
            self.take_focus()
            self.settings_open(not self.panel.settings)
        elif self.panel.settings:
            return
        elif (self.cfg.show_herdr and self.fraction == 1 and self.expanded
              and 14 <= x <= 346 and 0 <= row_y < 94):
            pages = self.panel.pages()
            if pages:
                session, agents = pages[self.panel.page]
                if row_y < 28:
                    self.panel.page = (self.panel.page+1) % len(pages)
                    self.panel.update()
                else:
                    index = int((row_y-28)//21)
                    if self.herdr and index < len(agents):
                        self.herdr.focus(session, agents[index])
        elif self.expanded and not self.panel.settings and x >= 240 and y >= height-45:
            self.refresh()
            self.panel.animate()
        elif self.pinned:
            self.pinned = False
            if not self.cfg.hover:
                self.expand(False)
            elif not self.inside:
                self.leave_timer.start()
        else:
            self.pinned = True
            self.hover_timer.stop()
            self.leave_timer.stop()
            if self.expanded:
                self.take_focus()
            else:
                self.expand(True)
