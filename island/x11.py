"""Observe EWMH window state only. Never select input events."""
from PyQt6.QtCore import QObject, QSocketNotifier
from Xlib import X, display, error


class Desktop(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.d = display.Display()
        self.root = self.d.screen().root
        atom = self.d.intern_atom
        self.active = atom("_NET_ACTIVE_WINDOW")
        self.state = atom("_NET_WM_STATE")
        self.full = atom("_NET_WM_STATE_FULLSCREEN")
        self.composite = bool(self.d.get_selection_owner(
            atom(f"_NET_WM_CM_S{self.d.get_default_screen()}")))
        self.client = None
        self.previous_focus = None
        self.root.change_attributes(event_mask=X.PropertyChangeMask)
        self.notify = QSocketNotifier(self.d.fileno(), QSocketNotifier.Type.Read, self)
        self.notify.activated.connect(self.drain)
        self.d.flush()

    def drain(self):
        while self.d.pending_events():
            event = self.d.next_event()
            if event.type == X.PropertyNotify and event.atom in (self.active, self.state):
                self.check()
            elif event.type == X.DestroyNotify:
                self.check()

    def check(self):
        prop = self.root.get_full_property(self.active, X.AnyPropertyType)
        wid = prop.value[0] if prop and len(prop.value) else 0
        if self.client and self.client.id != wid:
            self.client.change_attributes(event_mask=0, onerror=error.CatchError(error.BadWindow))
            self.client = None
        fullscreen = False
        if wid:
            if not self.client:
                self.client = self.d.create_resource_object("window", wid)
                self.client.change_attributes(event_mask=X.PropertyChangeMask | X.StructureNotifyMask,
                                              onerror=error.CatchError(error.BadWindow))
            try:
                states = self.client.get_full_property(self.state, X.AnyPropertyType)
                fullscreen = bool(states and self.full in states.value)
            except error.BadWindow:
                self.client = None
        if fullscreen:
            self.window.collapse_immediately()
            self.window.hide()
        elif self.window.isHidden():
            self.window.show()

    def remember_focus(self):
        # XFWM does not manage focus restoration for override-redirect windows.
        self.previous_focus = self.d.get_input_focus().focus

    def restore_focus(self):
        target, self.previous_focus = self.previous_focus, None
        if not hasattr(target, "id") or target.id == int(self.window.winId()):
            return
        current = self.d.get_input_focus().focus
        if getattr(current, "id", None) == int(self.window.winId()):
            target.set_input_focus(X.RevertToPointerRoot, X.CurrentTime,
                                   onerror=error.CatchError(error.BadWindow, error.BadMatch))
            self.d.flush()

    def close(self):
        self.notify.setEnabled(False)
        self.d.close()
